import 'dart:async';
import 'package:cached_network_image/cached_network_image.dart';
import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:intl/intl.dart';
import '../../core/theme/app_theme.dart';
import '../../core/utils/noyabrsk_time.dart';
import '../../core/utils/scroll_bus.dart';
import '../../core/widgets/main_shell.dart';
import '../../data/models/event_model.dart';
import '../../data/models/home_models.dart';
import '../../data/repositories/api_repository.dart';
import 'widgets/banner_slider.dart';
import 'widgets/stories_section.dart';

class _AfishaEntry {
  final DateTime groupDate;
  final EventModel event;
  final String? timeLabel;
  final String? periodRangeLabel;

  const _AfishaEntry({
    required this.groupDate,
    required this.event,
    this.timeLabel,
    this.periodRangeLabel,
  });
}

class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key});

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> with WidgetsBindingObserver {
  static const int _initialPageSize = 5;
  static const int _pageStep = 10;

  final ScrollController _scrollController = ScrollController();
  final GlobalKey _afishaKey = GlobalKey();

  List<StoryItem> _stories = [];
  List<BannerItem> _banners = [];
  List<_AfishaEntry> _allEntries = [];

  int _visibleCount = _initialPageSize;
  Timer? _autoRefreshTimer;
  bool _isLoading = true;
  String? _loadError;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    ScrollBus.homeTop.addListener(_onScrollToTop);
    ScrollBus.homeAfisha.addListener(_onScrollToAfisha);
    _loadHome();
    _autoRefreshTimer = Timer.periodic(
      const Duration(seconds: 60),
      (_) => _loadHome(silent: true),
    );
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) {
      _loadHome(silent: true);
    }
  }

  void _onScrollToTop() {
    if (_scrollController.hasClients) {
      _scrollController.animateTo(
        0,
        duration: const Duration(milliseconds: 300),
        curve: Curves.easeOutCubic,
      );
    }
  }

  void _onScrollToAfisha() {
    final ctx = _afishaKey.currentContext;
    if (ctx != null) {
      Scrollable.ensureVisible(
        ctx,
        duration: const Duration(milliseconds: 350),
        curve: Curves.easeInOutCubic,
      );
    }
  }

  Future<void> _loadHome({bool silent = false}) async {
    if (!silent) {
      setState(() {
        _isLoading = true;
        _loadError = null;
      });
    }
    try {
      final data = await ApiRepository.fetchHome();
      if (!mounted) return;
      setState(() {
        _stories = data.stories;
        _banners = data.banners;
        _allEntries = _buildEntries(data.events);
        if (!silent) _visibleCount = _initialPageSize;
        _isLoading = false;
      });
    } catch (_) {
      if (!mounted) return;
      if (!silent) {
        setState(() {
          _isLoading = false;
          _loadError = 'Не удалось подключиться к API. Проверьте сеть и попробуйте снова.';
        });
      }
    }
  }

  List<_AfishaEntry> _buildEntries(List<EventModel> events) {
    final now = NoyabrskTime.now();
    final today = NoyabrskTime.dateOnly(now);
    final entries = <_AfishaEntry>[];

    for (final event in events) {
      if (event.scheduleType == ScheduleType.period &&
          event.periodStart != null &&
          event.periodEnd != null) {
        final start = NoyabrskTime.dateOnly(event.periodStart!);
        final end = NoyabrskTime.dateOnly(event.periodEnd!);
        if (today.isAfter(end)) continue;
        final groupDate = today.isBefore(start) ? start : today;
        final rangeLabel =
            '${NoyabrskTime.formatShortDate(start)} — ${NoyabrskTime.formatShortDate(end)}';
        entries.add(_AfishaEntry(
          groupDate: groupDate,
          event: event,
          periodRangeLabel: rangeLabel,
        ));
      } else {
        for (final session in event.sessions) {
          if (session.isCompleted(now)) continue;
          final timeLabel = session.startTime == null
              ? null
              : (session.endTime != null
                  ? '${session.startTime} • ${session.endTime}'
                  : session.startTime);
          entries.add(_AfishaEntry(
            groupDate: NoyabrskTime.dateOnly(session.date),
            event: event,
            timeLabel: timeLabel,
          ));
        }
      }
    }

    entries.sort((a, b) => a.groupDate.compareTo(b.groupDate));
    return entries;
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _autoRefreshTimer?.cancel();
    ScrollBus.homeTop.removeListener(_onScrollToTop);
    ScrollBus.homeAfisha.removeListener(_onScrollToAfisha);
    _scrollController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    if (_isLoading && _allEntries.isEmpty) {
      return const Center(child: CircularProgressIndicator(color: Colors.white));
    }

    if (_loadError != null && _allEntries.isEmpty) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              const AppSvgIcon(AppIcons.warning, size: 42, color: Colors.white70),
              const SizedBox(height: 12),
              Text(
                _loadError!,
                textAlign: TextAlign.center,
                style: const TextStyle(color: Colors.white70),
              ),
              const SizedBox(height: 16),
              PrimaryGradientButton(
                label: 'Повторить',
                expand: false,
                onTap: _loadHome,
              ),
            ],
          ),
        ),
      );
    }

    final isDesktop = AppBreakpoints.isDesktop(context);
    final displayed = _allEntries.take(_visibleCount).toList();
    final monthHeader =
        DateFormat('MMMM yyyy', 'ru').format(NoyabrskTime.now()).toUpperCase();

    final grouped = <DateTime, List<_AfishaEntry>>{};
    for (final e in displayed) {
      grouped.putIfAbsent(e.groupDate, () => []).add(e);
    }

    final contentWidgets = <Widget>[
      const SizedBox(height: 8),
      if (_stories.isNotEmpty) StoriesSection(stories: _stories),
      const SizedBox(height: 16),
      if (_banners.isNotEmpty) BannerSlider(banners: _banners),
      const SizedBox(height: 24),
      ResponsiveContainer(
        child: Row(
          key: _afishaKey,
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          crossAxisAlignment: CrossAxisAlignment.baseline,
          textBaseline: TextBaseline.alphabetic,
          children: [
            Text('Афиша города', style: AppTypography.pageTitle(isDesktop)),
            Text(
              monthHeader,
              style: AppTypography.sectionCaption.copyWith(
                color: Colors.white.withValues(alpha: 0.85),
              ),
            ),
          ],
        ),
      ),
      const SizedBox(height: 14),
    ];

    var renderedCards = 0;
    var adIndex = 0;
    for (final entryGroup in grouped.entries) {
      contentWidgets.add(
        ResponsiveContainer(child: _buildDateBadge(entryGroup.key)),
      );

      if (isDesktop) {
        final items = entryGroup.value;
        contentWidgets.add(
          ResponsiveContainer(
            child: LayoutBuilder(
              builder: (ctx, constraints) {
                final itemWidth = (constraints.maxWidth - 16) / 2;
                return Wrap(
                  spacing: 16,
                  runSpacing: 16,
                  children: items
                      .map(
                        (e) => SizedBox(
                          width: itemWidth,
                          child: _EventCard(entry: e, isDesktop: true),
                        ),
                      )
                      .toList(),
                );
              },
            ),
          ),
        );
      } else {
        for (final item in entryGroup.value) {
          contentWidgets.add(
            ResponsiveContainer(
              child: _EventCard(entry: item, isDesktop: false),
            ),
          );
          renderedCards++;
          if (renderedCards % 3 == 0) {
            contentWidgets.add(
              ResponsiveContainer(child: _buildAdBanner(adIndex)),
            );
            adIndex++;
          }
        }
      }
      contentWidgets.add(const SizedBox(height: 8));
    }

    if (_visibleCount < _allEntries.length) {
      contentWidgets.add(
        ResponsiveContainer(
          child: Padding(
            padding: const EdgeInsets.only(top: 6),
            child: PrimaryGradientButton(
              label: 'Показать ещё мероприятия',
              onTap: () => setState(() => _visibleCount += _pageStep),
            ),
          ),
        ),
      );
    }

    if (isDesktop) {
      contentWidgets.add(const DesktopFooter());
    } else {
      contentWidgets.add(const SizedBox(height: 108));
    }

    return RefreshIndicator(
      color: AppColors.accentCyan,
      backgroundColor: AppColors.bgDark,
      onRefresh: _loadHome,
      child: ListView(controller: _scrollController, children: contentWidgets),
    );
  }

  Widget _buildDateBadge(DateTime date) {
    final day = DateFormat('d', 'ru').format(date);
    final month = DateFormat('MMMM', 'ru').format(date).toUpperCase();
    final weekday = DateFormat('EE', 'ru').format(date).toUpperCase();

    return Padding(
      padding: const EdgeInsets.only(top: 8, bottom: 10),
      child: Align(
        alignment: Alignment.centerLeft,
        child: Container(
          padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(AppSpacing.radiusSm),
            border: Border.all(color: Colors.white, width: 1),
            color: Colors.white.withValues(alpha: 0.06),
          ),
          child: Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              Text(
                day,
                style: const TextStyle(
                  fontFamily: AppTypography.fontFamily,
                  color: Colors.white,
                  fontSize: 20,
                  fontWeight: FontWeight.w700,
                  height: 1.0,
                ),
              ),
              const SizedBox(width: 8),
              Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                mainAxisSize: MainAxisSize.min,
                children: [
                  Text(
                    month,
                    style: const TextStyle(
                      fontFamily: AppTypography.fontFamily,
                      color: Colors.white,
                      fontSize: 10,
                      fontWeight: FontWeight.w700,
                      height: 1.1,
                    ),
                  ),
                  Text(
                    weekday,
                    style: TextStyle(
                      fontFamily: AppTypography.fontFamily,
                      color: Colors.white.withValues(alpha: 0.72),
                      fontSize: 10,
                      fontWeight: FontWeight.w400,
                      height: 1.1,
                    ),
                  ),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildAdBanner(int index) {
    final ads = [
      (
        title: 'Время быть вместе!',
        subtitle: 'Новый год в Москве заряжает добром',
        colors: [const Color(0xFFD9436B), const Color(0xFFEA537B)],
        accentIcon: Icons.celebration_outlined,
      ),
      (
        title: 'Голосуй онлайн!',
        subtitle: 'И получи 5000 баллов на счет',
        colors: [const Color(0xFF008B74), const Color(0xFF00A88D)],
        accentIcon: Icons.location_city_outlined,
      ),
      (
        title: 'Партнёры «Я-Город»',
        subtitle: 'Городские события и спецпредложения',
        colors: [const Color(0xFF258DE1), const Color(0xFF157FFF)],
        accentIcon: Icons.star_outline_rounded,
      ),
    ];
    final ad = ads[index % ads.length];

    return Container(
      height: 156,
      margin: const EdgeInsets.only(bottom: 12),
      clipBehavior: Clip.antiAlias,
      decoration: BoxDecoration(
        gradient: LinearGradient(
          colors: ad.colors,
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
        ),
        borderRadius: BorderRadius.circular(AppSpacing.radiusLg),
      ),
      child: Stack(
        children: [
          Positioned(
            right: -12,
            bottom: -14,
            child: Icon(
              ad.accentIcon,
              size: 136,
              color: Colors.white.withValues(alpha: 0.18),
            ),
          ),
          Padding(
            padding: const EdgeInsets.fromLTRB(18, 14, 16, 14),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'РЕКЛАМА',
                  style: AppTypography.sectionCaption.copyWith(
                    color: Colors.white.withValues(alpha: 0.90),
                  ),
                ),
                const Spacer(),
                Text(
                  ad.title,
                  style: const TextStyle(
                    fontFamily: AppTypography.fontFamily,
                    color: Colors.white,
                    fontSize: 24,
                    fontWeight: FontWeight.w700,
                    height: 1.15,
                  ),
                ),
                const SizedBox(height: 6),
                Row(
                  crossAxisAlignment: CrossAxisAlignment.end,
                  children: [
                    Expanded(
                      child: Text(
                        ad.subtitle,
                        style: TextStyle(
                          fontFamily: AppTypography.fontFamily,
                          color: Colors.white.withValues(alpha: 0.94),
                          fontSize: 14,
                          fontWeight: FontWeight.w400,
                        ),
                      ),
                    ),
                    const SizedBox(width: 8),
                    Container(
                      padding: const EdgeInsets.symmetric(
                        horizontal: 7,
                        vertical: 4,
                      ),
                      decoration: BoxDecoration(
                        color: Colors.white.withValues(alpha: 0.25),
                        borderRadius: BorderRadius.circular(8),
                      ),
                      child: const Text(
                        '16+',
                        style: TextStyle(
                          fontFamily: AppTypography.fontFamily,
                          color: Colors.white,
                          fontSize: 11,
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                    ),
                  ],
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class _EventCard extends StatelessWidget {
  final _AfishaEntry entry;
  final bool isDesktop;

  const _EventCard({required this.entry, required this.isDesktop});

  String? _normalizeCategory(String raw) {
    final c = raw.trim();
    if (c.isEmpty || c.toLowerCase() == 'другое') return null;
    return c.toUpperCase();
  }

  @override
  Widget build(BuildContext context) {
    final event = entry.event;
    final timeText = entry.periodRangeLabel ?? entry.timeLabel;
    final priceText = event.displayPrice;
    final categoryLabel = _normalizeCategory(event.category);
    final radius = isDesktop ? AppSpacing.radiusLg : AppSpacing.radiusMd;

    return Padding(
      padding: EdgeInsets.only(bottom: isDesktop ? 0 : 12),
      child: InteractiveScale(
        onTap: () => context.push('/home/event', extra: event),
        child: Container(
          height: isDesktop ? 196 : 156,
          padding: EdgeInsets.all(isDesktop ? 14 : 4),
          decoration: BoxDecoration(
            color: AppColors.surfaceIce,
            borderRadius: BorderRadius.circular(radius),
          ),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              ClipRRect(
                borderRadius: BorderRadius.circular(14.4),
                child: SizedBox(
                  width: isDesktop ? 128 : 96,
                  child: event.coverUrl != null
                      ? CachedNetworkImage(
                          imageUrl: event.coverUrl!,
                          fit: BoxFit.cover,
                          errorWidget: (_, _, _) => _fallbackPoster(),
                        )
                      : _fallbackPoster(),
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Padding(
                  padding: const EdgeInsets.fromLTRB(0, 8, 8, 8),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            event.title,
                            maxLines: 2,
                            overflow: TextOverflow.ellipsis,
                            style: AppTypography.cardTitle(isDesktop),
                          ),
                          const SizedBox(height: 4),
                          Text(
                            event.venueName,
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: AppTypography.cardSubtitle(isDesktop),
                          ),
                        ],
                      ),
                      Row(
                        children: [
                          if (categoryLabel != null) ...[
                            Container(
                              padding: const EdgeInsets.symmetric(
                                horizontal: 8,
                                vertical: 4,
                              ),
                              decoration: BoxDecoration(
                                color: AppColors.badgeDark,
                                borderRadius: BorderRadius.circular(AppSpacing.radiusSm),
                              ),
                              child: Text(
                                categoryLabel,
                                style: const TextStyle(
                                  fontFamily: AppTypography.fontFamily,
                                  color: AppColors.badgeCyanText,
                                  fontSize: 9,
                                  fontWeight: FontWeight.w700,
                                  letterSpacing: 0.4,
                                ),
                              ),
                            ),
                            const SizedBox(width: 4),
                          ],
                          if (priceText != null)
                            ClipPath(
                              clipper: const TicketClipper(notchesPerSide: 3),
                              child: Container(
                                padding: const EdgeInsets.symmetric(
                                  horizontal: 8,
                                  vertical: 4,
                                ),
                                color: AppColors.ticketBlue,
                                child: Text(
                                  priceText,
                                  style: const TextStyle(
                                    fontFamily: AppTypography.fontFamily,
                                    color: AppColors.textDark,
                                    fontSize: 9.5,
                                    fontWeight: FontWeight.w700,
                                  ),
                                ),
                              ),
                            ),
                          const Spacer(),
                          if (timeText != null && timeText.isNotEmpty) ...[
                            Flexible(
                              child: Container(
                                padding: const EdgeInsets.symmetric(
                                  horizontal: 5,
                                  vertical: 2.5,
                                ),
                                decoration: BoxDecoration(
                                  borderRadius: BorderRadius.circular(AppSpacing.radiusSm),
                                  border: Border.all(
                                    color: AppColors.timeBorder,
                                    width: 1,
                                  ),
                                ),
                                child: Row(
                                  mainAxisSize: MainAxisSize.min,
                                  children: [
                                    const AppSvgIcon(
                                      AppIcons.clock,
                                      size: 11,
                                      color: AppColors.textDark,
                                    ),
                                    const SizedBox(width: 3),
                                    Flexible(
                                      child: Text(
                                        timeText,
                                        maxLines: 1,
                                        overflow: TextOverflow.ellipsis,
                                        style: const TextStyle(
                                          fontFamily: AppTypography.fontFamily,
                                          color: AppColors.textDark,
                                          fontSize: 9.5,
                                          fontWeight: FontWeight.w400,
                                        ),
                                      ),
                                    ),
                                  ],
                                ),
                              ),
                            ),
                            const SizedBox(width: 4),
                          ],
                          if (event.ageRating.isNotEmpty)
                            Container(
                              padding: const EdgeInsets.symmetric(
                                horizontal: 5,
                                vertical: 3,
                              ),
                              decoration: BoxDecoration(
                                color: AppColors.ageBadgeBg,
                                borderRadius: BorderRadius.circular(AppSpacing.radiusSm),
                              ),
                              child: Text(
                                event.ageRating,
                                style: const TextStyle(
                                  fontFamily: AppTypography.fontFamily,
                                  color: AppColors.badgeDark,
                                  fontSize: 9.5,
                                  fontWeight: FontWeight.w600,
                                ),
                              ),
                            ),
                        ],
                      ),
                    ],
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _fallbackPoster() => Container(
        color: AppColors.badgeDark,
        child: const Icon(Icons.event, color: Colors.white54, size: 32),
      );
}
