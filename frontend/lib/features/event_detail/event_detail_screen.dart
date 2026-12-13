import 'dart:ui';
import 'package:cached_network_image/cached_network_image.dart';
import 'package:flutter/material.dart';
import 'package:intl/intl.dart';
import 'package:url_launcher/url_launcher.dart';
import 'package:video_player/video_player.dart';
import '../../core/theme/app_theme.dart';
import '../../core/utils/noyabrsk_time.dart';
import '../../core/widgets/main_shell.dart';
import '../../data/models/event_model.dart';
import '../not_found/not_found_screen.dart';

class EventDetailScreen extends StatefulWidget {
  final EventModel event;
  const EventDetailScreen({super.key, required this.event});

  @override
  State<EventDetailScreen> createState() => _EventDetailScreenState();
}

class _EventDetailScreenState extends State<EventDetailScreen> {
  VideoPlayerController? _videoController;

  @override
  void initState() {
    super.initState();
    if (widget.event.videoUrl != null && widget.event.videoUrl!.isNotEmpty) {
      final ctrl =
          VideoPlayerController.networkUrl(Uri.parse(widget.event.videoUrl!));
      _videoController = ctrl;
      ctrl.initialize().then((_) {
        if (mounted) setState(() {});
      }).catchError((_) {});
    }
  }

  @override
  void dispose() {
    _videoController?.dispose();
    super.dispose();
  }

  bool _isFinished() {
    final now = NoyabrskTime.now();
    final event = widget.event;
    if (event.scheduleType == ScheduleType.period && event.periodEnd != null) {
      return NoyabrskTime.dateOnly(now)
          .isAfter(NoyabrskTime.dateOnly(event.periodEnd!));
    }
    if (event.sessions.isEmpty) return false;
    return event.sessions.every((s) => s.isCompleted(now));
  }

  String _headerDateBadge(EventModel event) {
    if (event.sessions.isNotEmpty) {
      final s = event.sessions.first;
      return AppFormatters.formatDateWithMonthUpper(
        s.date,
        timeStr: s.startTime ?? '',
      ).replaceAll(RegExp(r',\s*$'), '');
    }
    if (event.scheduleType == ScheduleType.period &&
        event.periodStart != null) {
      return DateFormat('d MMMM', 'ru').format(event.periodStart!).toUpperCase();
    }
    return '';
  }

  String _detailsScheduleText(EventModel event) {
    final isMultiDayPeriod = event.scheduleType == ScheduleType.period &&
        event.periodStart != null &&
        event.periodEnd != null &&
        NoyabrskTime.dateOnly(event.periodStart!) !=
            NoyabrskTime.dateOnly(event.periodEnd!);

    if (isMultiDayPeriod) {
      return '${NoyabrskTime.formatAfishaDate(event.periodStart!)} — '
          '${NoyabrskTime.formatAfishaDate(event.periodEnd!)}';
    }
    if (event.sessions.isEmpty) {
      if (event.periodStart != null) {
        return NoyabrskTime.formatAfishaDate(event.periodStart!);
      }
      return 'Дата уточняется';
    }
    return event.sessions.map((s) {
      final dayMonth = DateFormat('d MMMM', 'ru').format(s.date);
      final validEnd = s.endTime != null &&
          s.endTime!.trim().isNotEmpty &&
          s.endTime!.trim() != '23:59';
      final time = s.startTime == null
          ? ''
          : (validEnd ? ', ${s.startTime} — ${s.endTime}' : ', ${s.startTime}');
      return '$dayMonth$time';
    }).join('\n');
  }

  Future<void> _openMap(EventModel event) async {
    final target = (event.mapUrl != null && event.mapUrl!.trim().isNotEmpty)
        ? event.mapUrl!.trim()
        : 'https://yandex.ru/maps/?text=${Uri.encodeComponent('Ноябрьск, ${event.venueAddress.isNotEmpty ? event.venueAddress : event.venueName}')}';
    await launchUrl(Uri.parse(target), mode: LaunchMode.externalApplication);
  }

  void _openGalleryPreview(BuildContext context, String url) {
    showDialog(
      context: context,
      builder: (_) => Dialog(
        backgroundColor: Colors.black,
        insetPadding: const EdgeInsets.all(12),
        child: Stack(
          children: [
            InteractiveViewer(
              child: CachedNetworkImage(
                imageUrl: url,
                fit: BoxFit.contain,
                errorWidget: (_, _, _) => const SizedBox(
                  height: 240,
                  child: Center(
                    child: Icon(Icons.broken_image, color: Colors.white54, size: 48),
                  ),
                ),
              ),
            ),
            Positioned(
              top: 4,
              right: 4,
              child: IconButton(
                icon: const AppSvgIcon(AppIcons.close, size: 22, color: Colors.white),
                onPressed: () => Navigator.pop(context),
              ),
            ),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    if (_isFinished()) return const NotFoundScreen();
    final event = widget.event;
    final isDesktop = AppBreakpoints.isDesktop(context);
    final priceText = event.displayPrice;
    final headerDate = _headerDateBadge(event);
    final sliderImages = <String>[
      ...event.galleryUrls,
      if (event.galleryUrls.isEmpty &&
          event.coverUrl != null &&
          event.coverUrl!.isNotEmpty)
        event.coverUrl!,
    ];

    return Scaffold(
      backgroundColor: Colors.transparent,
      body: ListView(
        padding: EdgeInsets.only(
          top: 6,
          bottom: isDesktop ? 0 : MediaQuery.paddingOf(context).bottom + 20,
        ),
        children: [
          ResponsiveContainer(
            child: Align(
              alignment: Alignment.centerLeft,
              child: FigmaBackPillButton(
                label: 'К афише',
                onTap: () => Navigator.of(context).pop(),
              ),
            ),
          ),
          const SizedBox(height: 16),
          ResponsiveContainer(
            padding: isDesktop ? null : EdgeInsets.zero,
            child: Column(
              children: [
                if (event.coverUrl != null && event.coverUrl!.isNotEmpty)
                  ClipRRect(
                    borderRadius: const BorderRadius.vertical(
                      top: Radius.circular(24),
                    ),
                    child: ConstrainedBox(
                      constraints: BoxConstraints(
                        minHeight: isDesktop ? 280 : 220,
                        maxHeight: isDesktop ? 520 : 480,
                      ),
                      child: Stack(
                        alignment: Alignment.center,
                        children: [
                          Positioned.fill(
                            child: ImageFiltered(
                              imageFilter: ImageFilter.blur(
                                sigmaX: 18,
                                sigmaY: 18,
                              ),
                              child: ColorFiltered(
                                colorFilter: ColorFilter.mode(
                                  AppColors.bgDark.withValues(alpha: 0.45),
                                  BlendMode.darken,
                                ),
                                child: CachedNetworkImage(
                                  imageUrl: event.coverUrl!,
                                  fit: BoxFit.cover,
                                  errorWidget: (_, _, _) =>
                                      Container(color: AppColors.bgDark),
                                ),
                              ),
                            ),
                          ),
                          CachedNetworkImage(
                            imageUrl: event.coverUrl!,
                            width: double.infinity,
                            fit: BoxFit.contain,
                            filterQuality: FilterQuality.high,
                            errorWidget: (_, _, _) => const SizedBox.shrink(),
                          ),
                        ],
                      ),
                    ),
                  ),
                Container(
                  width: double.infinity,
                  padding: EdgeInsets.fromLTRB(
                    isDesktop ? 40 : 22,
                    16,
                    isDesktop ? 40 : 22,
                    24,
                  ),
                  decoration: BoxDecoration(
                    color: AppColors.surfaceIce,
                    borderRadius: BorderRadius.vertical(
                      top: (event.coverUrl != null && event.coverUrl!.isNotEmpty)
                          ? Radius.zero
                          : const Radius.circular(24),
                      bottom: sliderImages.isNotEmpty
                          ? Radius.zero
                          : const Radius.circular(24),
                    ),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        children: [
                          Container(
                            height: 22,
                            padding: const EdgeInsets.symmetric(horizontal: 9),
                            decoration: BoxDecoration(
                              color: AppColors.badgeDark,
                              borderRadius: BorderRadius.circular(AppSpacing.radiusSm),
                            ),
                            alignment: Alignment.center,
                            child: Text(
                              event.displayCategory,
                              style: const TextStyle(
                                fontFamily: AppTypography.fontFamily,
                                color: AppColors.accentCyan,
                                fontSize: 8,
                                height: 12 / 8,
                                letterSpacing: 0.4,
                                fontWeight: FontWeight.w400,
                              ),
                            ),
                          ),
                          if (headerDate.isNotEmpty) ...[
                            const SizedBox(width: 8),
                            Flexible(
                              child: Container(
                                height: 22,
                                padding: const EdgeInsets.symmetric(horizontal: 5),
                                decoration: BoxDecoration(
                                  borderRadius: BorderRadius.circular(AppSpacing.radiusSm),
                                  border: Border.all(color: AppColors.timeBorder),
                                ),
                                child: Row(
                                  mainAxisSize: MainAxisSize.min,
                                  children: [
                                    const AppSvgIcon(
                                      AppIcons.clock,
                                      size: 12,
                                      color: AppColors.textDark,
                                    ),
                                    const SizedBox(width: 6),
                                    Flexible(
                                      child: Text(
                                        headerDate,
                                        maxLines: 1,
                                        overflow: TextOverflow.ellipsis,
                                        style: const TextStyle(
                                          fontFamily: AppTypography.fontFamily,
                                          color: AppColors.textDark,
                                          fontSize: 8,
                                          height: 12 / 8,
                                          fontWeight: FontWeight.w400,
                                        ),
                                      ),
                                    ),
                                  ],
                                ),
                              ),
                            ),
                          ],
                          const SizedBox(width: 8),
                          Container(
                            height: 20,
                            padding: const EdgeInsets.symmetric(horizontal: 4),
                            decoration: BoxDecoration(
                              color: AppColors.ageBadgeBg,
                              borderRadius: BorderRadius.circular(AppSpacing.radiusSm),
                            ),
                            alignment: Alignment.center,
                            child: Text(
                              event.ageRating.trim().isNotEmpty
                                  ? event.ageRating.trim()
                                  : '0+',
                              style: const TextStyle(
                                fontFamily: AppTypography.fontFamily,
                                color: AppColors.textDark,
                                fontSize: 10,
                                height: 14 / 10,
                                fontWeight: FontWeight.w400,
                              ),
                            ),
                          ),
                        ],
                      ),
                      const SizedBox(height: 24),
                      Text(
                        event.title,
                        style: AppTypography.pageTitle(isDesktop).copyWith(
                          color: AppColors.textDark,
                        ),
                      ),
                      const SizedBox(height: 24),
                      const Text(
                        'О мероприятии',
                        style: TextStyle(
                          fontFamily: AppTypography.fontFamily,
                          color: AppColors.textDark,
                          fontSize: 16,
                          height: 20 / 16,
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                      const SizedBox(height: 16),
                      if (event.description.isNotEmpty) ...[
                        Text(event.description, style: AppTypography.body),
                        const SizedBox(height: 12),
                      ],
                      const Text(
                        'Внимание: В афише возможны изменения!',
                        style: AppTypography.body,
                      ),
                      if (_videoController != null &&
                          _videoController!.value.isInitialized) ...[
                        const SizedBox(height: 20),
                        ClipRRect(
                          borderRadius: BorderRadius.circular(AppSpacing.radiusMd),
                          child: Stack(
                            alignment: Alignment.center,
                            children: [
                              AspectRatio(
                                aspectRatio: _videoController!.value.aspectRatio,
                                child: VideoPlayer(_videoController!),
                              ),
                              CircleAvatar(
                                backgroundColor: Colors.black54,
                                radius: 26,
                                child: IconButton(
                                  icon: Icon(
                                    _videoController!.value.isPlaying
                                        ? Icons.pause
                                        : Icons.play_arrow,
                                    color: Colors.white,
                                    size: 28,
                                  ),
                                  onPressed: () {
                                    setState(() {
                                      _videoController!.value.isPlaying
                                          ? _videoController!.pause()
                                          : _videoController!.play();
                                    });
                                  },
                                ),
                              ),
                            ],
                          ),
                        ),
                      ],
                      const SizedBox(height: 32),
                      const Text(
                        'Подробности',
                        style: TextStyle(
                          fontFamily: AppTypography.fontFamily,
                          color: AppColors.textDark,
                          fontSize: 16,
                          height: 20 / 16,
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                      const SizedBox(height: 16),
                      Container(
                        width: double.infinity,
                        padding: EdgeInsets.fromLTRB(
                          isDesktop ? 24 : 8,
                          16,
                          isDesktop ? 16 : 8,
                          isDesktop ? 16 : 8,
                        ),
                        decoration: BoxDecoration(
                          color: AppColors.cardWhite,
                          borderRadius: BorderRadius.circular(AppSpacing.radiusMd),
                        ),
                        child: isDesktop
                            ? Row(
                                crossAxisAlignment: CrossAxisAlignment.center,
                                children: [
                                  Expanded(
                                    child: Column(
                                      crossAxisAlignment: CrossAxisAlignment.start,
                                      children: [
                                        const Text(
                                          'МЕСТО ПРОВЕДЕНИЯ',
                                          style: AppTypography.detailCardCaption,
                                        ),
                                        const SizedBox(height: 14),
                                        Text(
                                          event.venueName,
                                          style: const TextStyle(
                                            fontFamily: AppTypography.fontFamily,
                                            color: AppColors.textDark,
                                            fontWeight: FontWeight.w700,
                                            fontSize: 16,
                                            height: 24 / 16,
                                          ),
                                        ),
                                        if (event.venueAddress.isNotEmpty) ...[
                                          const SizedBox(height: 4),
                                          Text(
                                            event.venueAddress,
                                            style: const TextStyle(
                                              fontFamily: AppTypography.fontFamily,
                                              color: AppColors.textDark,
                                              fontSize: 14,
                                              height: 20 / 14,
                                            ),
                                          ),
                                        ],
                                      ],
                                    ),
                                  ),
                                  const SizedBox(width: 24),
                                  InteractiveScale(
                                    onTap: () => _openMap(event),
                                    child: ClipRRect(
                                      borderRadius: BorderRadius.circular(12),
                                      child: SizedBox(
                                        width: 420,
                                        height: 108,
                                        child: Image.asset(
                                          AppIcons.eventMapBgPng,
                                          fit: BoxFit.cover,
                                          alignment: Alignment.centerLeft,
                                        ),
                                      ),
                                    ),
                                  ),
                                ],
                              )
                            : Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  Padding(
                                    padding: const EdgeInsets.symmetric(horizontal: 16),
                                    child: Column(
                                      crossAxisAlignment: CrossAxisAlignment.start,
                                      children: [
                                        const Text(
                                          'МЕСТО ПРОВЕДЕНИЯ',
                                          style: AppTypography.detailCardCaption,
                                        ),
                                        const SizedBox(height: 16),
                                        Text(
                                          event.venueName,
                                          style: const TextStyle(
                                            fontFamily: AppTypography.fontFamily,
                                            color: AppColors.textDark,
                                            fontWeight: FontWeight.w700,
                                            fontSize: 14,
                                            height: 22 / 14,
                                          ),
                                        ),
                                        if (event.venueAddress.isNotEmpty) ...[
                                          const SizedBox(height: 4),
                                          Text(
                                            event.venueAddress,
                                            style: const TextStyle(
                                              fontFamily: AppTypography.fontFamily,
                                              color: AppColors.textDark,
                                              fontSize: 12,
                                              height: 18 / 12,
                                            ),
                                          ),
                                        ],
                                      ],
                                    ),
                                  ),
                                  const SizedBox(height: 18),
                                  Padding(
                                    padding: const EdgeInsets.only(left: 16, right: 8),
                                    child: InteractiveScale(
                                      onTap: () => _openMap(event),
                                      child: ClipRRect(
                                        borderRadius: BorderRadius.circular(12),
                                        child: SizedBox(
                                          height: 84,
                                          width: double.infinity,
                                          child: Image.asset(
                                            AppIcons.eventMapBgPng,
                                            fit: BoxFit.cover,
                                            alignment: Alignment.centerLeft,
                                          ),
                                        ),
                                      ),
                                    ),
                                  ),
                                ],
                              ),
                      ),
                      const SizedBox(height: 16),
                      Container(
                        width: double.infinity,
                        constraints: const BoxConstraints(minHeight: 96),
                        padding: const EdgeInsets.fromLTRB(24, 16, 24, 16),
                        decoration: BoxDecoration(
                          color: AppColors.cardWhite,
                          borderRadius: BorderRadius.circular(AppSpacing.radiusMd),
                        ),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          mainAxisAlignment: MainAxisAlignment.center,
                          children: [
                            const Text(
                              'ВРЕМЯ ПРОВЕДЕНИЯ',
                              style: AppTypography.detailCardCaption,
                            ),
                            const SizedBox(height: 16),
                            Text(
                              _detailsScheduleText(event),
                              style: const TextStyle(
                                fontFamily: AppTypography.fontFamily,
                                color: AppColors.textDark,
                                fontSize: 14,
                                height: 22 / 14,
                                fontWeight: FontWeight.w700,
                              ),
                            ),
                          ],
                        ),
                      ),
                      const SizedBox(height: 8),
                      Row(
                        children: [
                          Expanded(
                            flex: 124,
                            child: Container(
                              height: 96,
                              padding: const EdgeInsets.fromLTRB(24, 23, 16, 23),
                              decoration: BoxDecoration(
                                color: AppColors.cardWhite,
                                borderRadius: BorderRadius.circular(AppSpacing.radiusMd),
                              ),
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                                children: [
                                  const Text(
                                    'ВОЗРАСТ',
                                    style: AppTypography.detailCardCaption,
                                  ),
                                  Text(
                                    event.ageRating.isEmpty ? '0+' : event.ageRating,
                                    style: const TextStyle(
                                      fontFamily: AppTypography.fontFamily,
                                      color: AppColors.textDark,
                                      fontSize: 14,
                                      height: 22 / 14,
                                      fontWeight: FontWeight.w700,
                                    ),
                                  ),
                                ],
                              ),
                            ),
                          ),
                          const SizedBox(width: 12),
                          Expanded(
                            flex: 260,
                            child: Container(
                              height: 96,
                              padding: const EdgeInsets.fromLTRB(24, 23, 16, 23),
                              decoration: BoxDecoration(
                                color: AppColors.cardWhite,
                                borderRadius: BorderRadius.circular(AppSpacing.radiusMd),
                              ),
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                                children: [
                                  const Text(
                                    'СТОИМОСТЬ (РУБ)',
                                    style: AppTypography.detailCardCaption,
                                  ),
                                  Text(
                                    event.isFree
                                        ? 'Бесплатно'
                                        : (event.effectiveMinPrice != null
                                            ? '${event.effectiveMinPrice}'
                                            : (priceText ?? 'Уточняется')),
                                    style: const TextStyle(
                                      fontFamily: AppTypography.fontFamily,
                                      color: AppColors.textDark,
                                      fontSize: 14,
                                      height: 22 / 14,
                                      fontWeight: FontWeight.w700,
                                    ),
                                  ),
                                ],
                              ),
                            ),
                          ),
                        ],
                      ),
                    ],
                  ),
                ),
                if (sliderImages.isNotEmpty)
                  FigmaPhotoSlider(
                    imageUrls: sliderImages,
                    height: isDesktop ? 380 : 326,
                    onImageTap: (url) => _openGalleryPreview(context, url),
                  ),
                if (priceText != null ||
                    (event.ticketUrl != null && event.ticketUrl!.isNotEmpty))
                  Padding(
                    padding: const EdgeInsets.fromLTRB(22, 20, 22, 8),
                    child: Row(
                      mainAxisAlignment: MainAxisAlignment.end,
                      children: [
                        if (priceText != null)
                          ClipPath(
                            clipper: const TicketClipper.large(),
                            child: Container(
                              height: 48,
                              padding: const EdgeInsets.symmetric(horizontal: 20),
                              color: AppColors.ticketBlue,
                              alignment: Alignment.center,
                              child: Text(
                                priceText,
                                style: const TextStyle(
                                  fontFamily: AppTypography.fontFamily,
                                  color: AppColors.textDark,
                                  fontSize: 16,
                                  height: 24 / 16,
                                  fontWeight: FontWeight.w600,
                                ),
                              ),
                            ),
                          ),
                        if (priceText != null &&
                            event.ticketUrl != null &&
                            event.ticketUrl!.isNotEmpty)
                          const SizedBox(width: 8),
                        if (event.ticketUrl != null &&
                            event.ticketUrl!.isNotEmpty)
                          PrimaryGradientButton(
                            label: 'Купить билет',
                            height: 48,
                            fontSize: 12,
                            expand: false,
                            padding: const EdgeInsets.symmetric(horizontal: 24),
                            onTap: () => launchUrl(
                              Uri.parse(event.ticketUrl!),
                              mode: LaunchMode.externalApplication,
                            ),
                          ),
                      ],
                    ),
                  ),
              ],
            ),
          ),
          if (isDesktop) const DesktopFooter(),
        ],
      ),
    );
  }
}
