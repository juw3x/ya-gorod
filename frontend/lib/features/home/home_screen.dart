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
import '../../data/models/news_model.dart';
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
      final homeFuture = ApiRepository.fetchHome();
      final newsFuture = ApiRepository.fetchNews(
        category: NewsCategory.all,
        offset: 0,
        limit: 80,
      ).then<NewsPage?>((value) => value).catchError((_) => null);

      final data = await homeFuture;
      final newsPage = await newsFuture;
      if (!mounted) return;

      final newsList = [...(newsPage?.items ?? const <NewsItem>[])];
      newsList.sort((a, b) {
        final aHasMedia = (a.coverUrl != null && a.coverUrl!.isNotEmpty) ||
            (a.videoUrl != null && a.videoUrl!.isNotEmpty);
        final bHasMedia = (b.coverUrl != null && b.coverUrl!.isNotEmpty) ||
            (b.videoUrl != null && b.videoUrl!.isNotEmpty);
        if (aHasMedia == bHasMedia) return 0;
        return aHasMedia ? -1 : 1;
      });

      final newsAsStories = newsList
          .map(
            (n) => StoryItem(
              id: 'news_${n.id}',
              title: n.title,
              previewUrl: n.coverUrl,
              mediaUrl: (n.videoUrl != null && n.videoUrl!.isNotEmpty)
                  ? n.videoUrl
                  : n.coverUrl,
              isVideo: n.videoUrl != null && n.videoUrl!.isNotEmpty,
              description: n.content.isNotEmpty ? n.content : n.title,
            ),
          )
          .toList();

      final seenIds = <String>{};
      final seenMedia = <String>{};
      final seenText = <String>{};
      final mergedStories = <StoryItem>[];

      void addUniqueStory(StoryItem s, {String? rawId}) {
        final idKey = (rawId ?? s.id).replaceFirst(RegExp(r'^news_'), '').trim();
        final mediaKey = (s.mediaUrl ?? s.previewUrl ?? '').trim();
        final rawText = (s.description ?? s.title).trim().toLowerCase();
        final textKey = rawText.length > 60 ? rawText.substring(0, 60) : rawText;

        if (idKey.isNotEmpty && seenIds.contains(idKey)) return;
        if (mediaKey.isNotEmpty && seenMedia.contains(mediaKey)) return;
        if (textKey.isNotEmpty && seenText.contains(textKey)) return;

        if (idKey.isNotEmpty) seenIds.add(idKey);
        if (mediaKey.isNotEmpty) seenMedia.add(mediaKey);
        if (textKey.isNotEmpty) seenText.add(textKey);
        mergedStories.add(s);
      }

      for (final s in data.stories) {
        addUniqueStory(s);
      }
      for (final s in newsAsStories) {
        addUniqueStory(s);
      }

      setState(() {
        _stories = mergedStories;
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
      final isMultiDayPeriod = event.scheduleType == ScheduleType.period &&
          event.periodStart != null &&
          event.periodEnd != null &&
          NoyabrskTime.dateOnly(event.periodStart!) !=
              NoyabrskTime.dateOnly(event.periodEnd!);

      if (isMultiDayPeriod) {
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
      } else if (event.sessions.isNotEmpty) {
        for (final session in event.sessions) {
          if (session.isCompleted(now)) continue;
          final validEnd = session.endTime != null &&
              session.endTime!.trim().isNotEmpty &&
              session.endTime!.trim() != '23:59';
          final timeLabel = session.startTime == null
              ? null
              : (validEnd
                  ? '${session.startTime} • ${session.endTime}'
                  : session.startTime);
          entries.add(_AfishaEntry(
            groupDate: NoyabrskTime.dateOnly(session.date),
            event: event,
            timeLabel: timeLabel,
          ));
        }
      } else if (event.periodStart != null) {
        final start = NoyabrskTime.dateOnly(event.periodStart!);
        if (today.isAfter(start)) continue;
        entries.add(_AfishaEntry(
          groupDate: start,
          event: event,
        ));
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
    final now = NoyabrskTime.now();
    const nominativeMonths = [
      'ЯНВАРЬ',
      'ФЕВРАЛЬ',
      'МАРТ',
      'АПРЕЛЬ',
      'МАЙ',
      'ИЮНЬ',
      'ИЮЛЬ',
      'АВГУСТ',
      'СЕНТЯБРЬ',
      'ОКТЯБРЬ',
      'НОЯБРЬ',
      'ДЕКАБРЬ',
    ];
    final monthHeader = '${nominativeMonths[now.month - 1]} ${now.year}';

    final grouped = <DateTime, List<_AfishaEntry>>{};
    for (final e in displayed) {
      grouped.putIfAbsent(e.groupDate, () => []).add(e);
    }

    final contentWidgets = <Widget>[
      const SizedBox(height: 12),
      StoriesSection(stories: _stories),
      const SizedBox(height: 20),
      if (_banners.isNotEmpty) BannerSlider(banners: _banners),
      const SizedBox(height: 28),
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
              style: AppTypography.sectionCaption.copyWith(color: Colors.white),
            ),
          ],
        ),
      ),
      const SizedBox(height: 14),
    ];

    if (grouped.isEmpty) {
      contentWidgets.add(
        ResponsiveContainer(
          child: Container(
            width: double.infinity,
            padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 28),
            decoration: BoxDecoration(
              color: AppColors.surfaceIce.withValues(alpha: 0.16),
              borderRadius: BorderRadius.circular(AppSpacing.radiusMd),
              border: Border.all(
                color: Colors.white.withValues(alpha: 0.25),
                width: 1,
              ),
            ),
            child: const Text(
              'Ближайших мероприятий пока нет',
              textAlign: TextAlign.center,
              style: TextStyle(
                fontFamily: AppTypography.fontFamily,
                color: Colors.white,
                fontSize: 14,
                height: 20 / 14,
              ),
            ),
          ),
        ),
      );
    }

    var renderedCards = 0;
    var adIndex = 0;
    for (final entryGroup in grouped.entries) {
      contentWidgets.add(
        ResponsiveContainer(
          child: _buildDateBadge(entryGroup.key, isDesktop: isDesktop),
        ),
      );

      if (isDesktop) {
        final items = entryGroup.value;
        contentWidgets.add(
          ResponsiveContainer(
            child: LayoutBuilder(
              builder: (ctx, constraints) {
                final itemWidth = (constraints.maxWidth - 20) / 2;
                return SizedBox(
                  width: constraints.maxWidth,
                  child: Wrap(
                    alignment: WrapAlignment.start,
                    spacing: 20,
                    runSpacing: 20,
                    children: items
                        .map(
                          (e) => SizedBox(
                            width: itemWidth,
                            child: _EventCard(entry: e, isDesktop: true),
                          ),
                        )
                        .toList(),
                  ),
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
      contentWidgets.add(SizedBox(height: isDesktop ? 24 : 8));
    }

    if (_visibleCount < _allEntries.length) {
      contentWidgets.add(
        ResponsiveContainer(
          child: Padding(
            padding: const EdgeInsets.only(top: 12),
            child: Center(
              child: SizedBox(
                width: isDesktop ? 278 : double.infinity,
                child: PrimaryGradientButton(
                  label: 'Показать еще мероприятия',
                  fontSize: 14,
                  onTap: () => setState(() => _visibleCount += _pageStep),
                ),
              ),
            ),
          ),
        ),
      );
    }

    if (isDesktop) {
      contentWidgets.add(const DesktopFooter());
    }

    return RefreshIndicator(
      color: AppColors.accentCyan,
      backgroundColor: AppColors.bgDark,
      onRefresh: _loadHome,
      child: ListView(
        controller: _scrollController,
        padding: EdgeInsets.only(
          bottom: isDesktop ? 0 : MediaQuery.paddingOf(context).bottom + 14,
        ),
        children: contentWidgets,
      ),
    );
  }

  Widget _buildDateBadge(DateTime date, {required bool isDesktop}) {
    final day = DateFormat('d', 'ru').format(date);
    final month = DateFormat('MMMM', 'ru').format(date).toUpperCase();
    final weekday = DateFormat('EE', 'ru').format(date).toUpperCase();

    return Padding(
      padding: EdgeInsets.only(top: isDesktop ? 12 : 8, bottom: isDesktop ? 16 : 10),
      child: Align(
        alignment: Alignment.centerLeft,
        child: Container(
          height: isDesktop ? 48 : 36,
          padding: EdgeInsets.symmetric(
            horizontal: isDesktop ? 14 : 8,
            vertical: 4,
          ),
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(
              isDesktop ? 12 : AppSpacing.radiusSm,
            ),
            border: Border.all(color: Colors.white, width: 1),
          ),
          child: Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              Text(
                day,
                style: TextStyle(
                  fontFamily: AppTypography.fontFamily,
                  color: Colors.white,
                  fontSize: isDesktop ? 30 : 24,
                  fontWeight: FontWeight.w700,
                  height: 1.0,
                ),
              ),
              SizedBox(width: isDesktop ? 12 : 8),
              Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  Text(
                    month,
                    style: TextStyle(
                      fontFamily: AppTypography.fontFamily,
                      color: Colors.white,
                      fontSize: isDesktop ? 11 : 8,
                      letterSpacing: 0.4,
                      fontWeight: FontWeight.w700,
                      height: isDesktop ? 1.2 : 11 / 8,
                    ),
                  ),
                  Text(
                    weekday,
                    style: TextStyle(
                      fontFamily: AppTypography.fontFamily,
                      color: Colors.white,
                      fontSize: isDesktop ? 11 : 8,
                      letterSpacing: 0.4,
                      fontWeight: FontWeight.w400,
                      height: isDesktop ? 1.2 : 11 / 8,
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
    final asset = AppIcons.adBanners[index % AppIcons.adBanners.length];
    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: ClipRRect(
        borderRadius: BorderRadius.circular(AppSpacing.radiusLg),
        child: AspectRatio(
          aspectRatio: 395 / 156,
          child: Image.asset(
            asset,
            fit: BoxFit.cover,
            filterQuality: FilterQuality.high,
          ),
        ),
      ),
    );
  }
}

class _EventCard extends StatelessWidget {
  final _AfishaEntry entry;
  final bool isDesktop;

  const _EventCard({required this.entry, required this.isDesktop});

  @override
  Widget build(BuildContext context) {
    final event = entry.event;
    final timeText = entry.periodRangeLabel ?? entry.timeLabel;
    final priceText = event.displayPrice;
    final categoryLabel = event.displayCategory;
    final ageLabel = event.ageRating.trim().isNotEmpty ? event.ageRating.trim() : '0+';
    final radius = isDesktop ? AppSpacing.radiusLg : AppSpacing.radiusMd;

    return Padding(
      padding: EdgeInsets.only(bottom: isDesktop ? 0 : 12),
      child: InteractiveScale(
        onTap: () => context.push('/home/event', extra: event),
        child: Container(
          height: isDesktop ? 198 : 156,
          padding: EdgeInsets.all(isDesktop ? 16 : 4),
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
                          filterQuality: FilterQuality.high,
                          errorWidget: (_, _, _) => _fallbackPoster(),
                        )
                      : _fallbackPoster(),
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Padding(
                  padding: const EdgeInsets.fromLTRB(0, 12, 8, 8),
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
                      SizedBox(
                        height: isDesktop ? 26 : 20,
                        child: Row(
                          children: [
                            Expanded(
                              child: Row(
                                children: [
                                  Flexible(
                                    child: Container(
                                      height: isDesktop ? 26 : 20,
                                      padding: EdgeInsets.symmetric(
                                        horizontal: isDesktop ? 10 : 6,
                                      ),
                                      decoration: BoxDecoration(
                                        color: AppColors.badgeDark,
                                        borderRadius: BorderRadius.circular(
                                          AppSpacing.radiusSm,
                                        ),
                                      ),
                                      alignment: Alignment.center,
                                      child: Text(
                                        categoryLabel,
                                        maxLines: 1,
                                        overflow: TextOverflow.ellipsis,
                                        softWrap: false,
                                        style: TextStyle(
                                          fontFamily: AppTypography.fontFamily,
                                          color: AppColors.accentCyan,
                                          fontSize: isDesktop ? 10 : 8,
                                          height: 1.2,
                                          letterSpacing: 0.3,
                                          fontWeight: FontWeight.w400,
                                        ),
                                      ),
                                    ),
                                  ),
                                  if (priceText != null) ...[
                                    SizedBox(width: isDesktop ? 8 : 4),
                                    ClipPath(
                                      clipper: const TicketClipper.small(),
                                      child: Container(
                                        height: isDesktop ? 26 : 20,
                                        padding: EdgeInsets.symmetric(
                                          horizontal: isDesktop ? 12 : 7,
                                        ),
                                        color: AppColors.ticketBlue,
                                        alignment: Alignment.center,
                                        child: Text(
                                          priceText.startsWith('от ')
                                              ? priceText
                                              : priceText.toUpperCase(),
                                          maxLines: 1,
                                          style: TextStyle(
                                            fontFamily: AppTypography.fontFamily,
                                            color: AppColors.textDark,
                                            fontSize: isDesktop ? 10 : 8,
                                            height: 1.2,
                                            fontWeight: FontWeight.w600,
                                          ),
                                        ),
                                      ),
                                    ),
                                  ],
                                ],
                              ),
                            ),
                            if (timeText != null && timeText.isNotEmpty) ...[
                              SizedBox(width: isDesktop ? 8 : 4),
                              Container(
                                height: isDesktop ? 26 : 20,
                                padding: EdgeInsets.symmetric(
                                  horizontal: isDesktop ? 8 : 5,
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
                                    AppSvgIcon(
                                      AppIcons.clock,
                                      size: isDesktop ? 13 : 11,
                                      color: AppColors.textDark,
                                    ),
                                    const SizedBox(width: 4),
                                    Text(
                                      timeText,
                                      maxLines: 1,
                                      style: TextStyle(
                                        fontFamily: AppTypography.fontFamily,
                                        color: AppColors.textDark,
                                        fontSize: isDesktop ? 12 : 10,
                                        height: 1.2,
                                        fontWeight: FontWeight.w400,
                                      ),
                                    ),
                                  ],
                                ),
                              ),
                            ],
                            SizedBox(width: isDesktop ? 8 : 4),
                            Container(
                              height: isDesktop ? 26 : 20,
                              padding: EdgeInsets.symmetric(
                                horizontal: isDesktop ? 6 : 4,
                              ),
                              decoration: BoxDecoration(
                                color: AppColors.ageBadgeBg,
                                borderRadius: BorderRadius.circular(AppSpacing.radiusSm),
                              ),
                              alignment: Alignment.center,
                              child: Text(
                                ageLabel,
                                style: TextStyle(
                                  fontFamily: AppTypography.fontFamily,
                                  color: AppColors.textDark,
                                  fontSize: isDesktop ? 12 : 10,
                                  height: 1.2,
                                  fontWeight: FontWeight.w400,
                                ),
                              ),
                            ),
                          ],
                        ),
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
