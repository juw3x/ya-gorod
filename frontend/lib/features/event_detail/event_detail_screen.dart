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
    if (event.scheduleType == ScheduleType.period &&
        event.periodStart != null) {
      return DateFormat('d MMMM', 'ru').format(event.periodStart!).toUpperCase();
    }
    if (event.sessions.isNotEmpty) {
      final s = event.sessions.first;
      return AppFormatters.formatDateWithMonthUpper(
        s.date,
        timeStr: s.startTime ?? '',
      ).replaceAll(RegExp(r',\s*$'), '');
    }
    return '';
  }

  String _detailsScheduleText(EventModel event) {
    if (event.scheduleType == ScheduleType.period &&
        event.periodStart != null &&
        event.periodEnd != null) {
      return '${NoyabrskTime.formatAfishaDate(event.periodStart!)} — '
          '${NoyabrskTime.formatAfishaDate(event.periodEnd!)}';
    }
    if (event.sessions.isEmpty) return 'Дата уточняется';
    final lines = event.sessions.map((s) {
      final dayMonth = DateFormat('d MMMM', 'ru').format(s.date);
      final time = s.startTime == null
          ? ''
          : (s.endTime != null ? ', ${s.startTime} — ${s.endTime}' : ', ${s.startTime}');
      return '$dayMonth$time';
    });
    return lines.join('\n');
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
        padding: EdgeInsets.only(top: 6, bottom: isDesktop ? 0 : 112),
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
          const SizedBox(height: 14),
          ResponsiveContainer(
            padding: isDesktop ? null : EdgeInsets.zero,
            child: Column(
              children: [
                if (event.coverUrl != null && event.coverUrl!.isNotEmpty)
                  ClipRRect(
                    borderRadius: const BorderRadius.vertical(
                      top: Radius.circular(24),
                    ),
                    child: CachedNetworkImage(
                      imageUrl: event.coverUrl!,
                      height: isDesktop ? 420 : 320,
                      width: double.infinity,
                      fit: BoxFit.cover,
                      errorWidget: (_, _, _) => const SizedBox.shrink(),
                    ),
                  ),
                Container(
                  width: double.infinity,
                  padding: EdgeInsets.fromLTRB(
                    isDesktop ? 40 : 22,
                    20,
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
                      Wrap(
                        spacing: 8,
                        runSpacing: 8,
                        crossAxisAlignment: WrapCrossAlignment.center,
                        children: [
                          if (event.category.trim().isNotEmpty &&
                              event.category.trim().toLowerCase() != 'другое')
                            Container(
                              padding: const EdgeInsets.symmetric(
                                horizontal: 10,
                                vertical: 4,
                              ),
                              decoration: BoxDecoration(
                                color: AppColors.badgeDark,
                                borderRadius: BorderRadius.circular(AppSpacing.radiusSm),
                              ),
                              child: Text(
                                event.category.toUpperCase(),
                                style: const TextStyle(
                                  fontFamily: AppTypography.fontFamily,
                                  color: AppColors.badgeCyanText,
                                  fontSize: 10,
                                  fontWeight: FontWeight.w700,
                                  letterSpacing: 0.4,
                                ),
                              ),
                            ),
                          if (headerDate.isNotEmpty)
                            Container(
                              padding: const EdgeInsets.symmetric(
                                horizontal: 7,
                                vertical: 3,
                              ),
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
                                  const SizedBox(width: 4),
                                  Text(
                                    headerDate,
                                    style: const TextStyle(
                                      fontFamily: AppTypography.fontFamily,
                                      color: AppColors.textDark,
                                      fontSize: 10,
                                      fontWeight: FontWeight.w400,
                                    ),
                                  ),
                                ],
                              ),
                            ),
                          if (event.ageRating.isNotEmpty)
                            Container(
                              padding: const EdgeInsets.symmetric(
                                horizontal: 7,
                                vertical: 4,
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
                                  fontSize: 10,
                                  fontWeight: FontWeight.w600,
                                ),
                              ),
                            ),
                        ],
                      ),
                      const SizedBox(height: 16),
                      Text(
                        event.title,
                        style: AppTypography.pageTitle(isDesktop).copyWith(
                          color: AppColors.textDark,
                        ),
                      ),
                      const SizedBox(height: 20),
                      const Text(
                        'О мероприятии',
                        style: TextStyle(
                          fontFamily: AppTypography.fontFamily,
                          color: AppColors.textDark,
                          fontSize: 16,
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                      const SizedBox(height: 8),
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
                      const SizedBox(height: 24),
                      const Text(
                        'Подробности',
                        style: TextStyle(
                          fontFamily: AppTypography.fontFamily,
                          color: AppColors.textDark,
                          fontSize: 18,
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                      const SizedBox(height: 12),
                      Container(
                        width: double.infinity,
                        padding: const EdgeInsets.all(16),
                        decoration: BoxDecoration(
                          color: AppColors.cardWhite,
                          borderRadius: BorderRadius.circular(AppSpacing.radiusMd),
                        ),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              'МЕСТО ПРОВЕДЕНИЯ',
                              style: AppTypography.sectionCaption.copyWith(
                                color: AppColors.textMuted,
                              ),
                            ),
                            const SizedBox(height: 8),
                            Text(
                              event.venueName,
                              style: const TextStyle(
                                fontFamily: AppTypography.fontFamily,
                                color: AppColors.textDark,
                                fontWeight: FontWeight.w700,
                                fontSize: 16,
                              ),
                            ),
                            if (event.venueAddress.isNotEmpty) ...[
                              const SizedBox(height: 4),
                              Text(
                                event.venueAddress,
                                style: const TextStyle(
                                  fontFamily: AppTypography.fontFamily,
                                  color: AppColors.textDark,
                                  fontSize: 13,
                                ),
                              ),
                            ],
                            const SizedBox(height: 12),
                            InteractiveScale(
                              onTap: () => _openMap(event),
                              child: Container(
                                height: 76,
                                width: double.infinity,
                                clipBehavior: Clip.antiAlias,
                                decoration: BoxDecoration(
                                  borderRadius: BorderRadius.circular(12),
                                  gradient: const LinearGradient(
                                    colors: [
                                      Color(0xFF9EB0C4),
                                      Color(0xFF8398B0),
                                    ],
                                    begin: Alignment.topLeft,
                                    end: Alignment.bottomRight,
                                  ),
                                ),
                                child: Stack(
                                  children: [
                                    Positioned.fill(
                                      child: CustomPaint(painter: _MapGridPainter()),
                                    ),
                                    Positioned(
                                      left: 14,
                                      bottom: 12,
                                      child: Container(
                                        padding: const EdgeInsets.symmetric(
                                          horizontal: 14,
                                          vertical: 6,
                                        ),
                                        decoration: BoxDecoration(
                                          color: Colors.black.withValues(alpha: 0.16),
                                          borderRadius: BorderRadius.circular(16),
                                          border: Border.all(
                                            color: Colors.white,
                                            width: 1,
                                          ),
                                        ),
                                        child: const Row(
                                          mainAxisSize: MainAxisSize.min,
                                          children: [
                                            Text(
                                              'Смотреть на карте',
                                              style: TextStyle(
                                                fontFamily: AppTypography.fontFamily,
                                                color: Colors.white,
                                                fontSize: 12,
                                                fontWeight: FontWeight.w400,
                                              ),
                                            ),
                                            SizedBox(width: 6),
                                            Icon(
                                              Icons.north_east,
                                              color: Colors.white,
                                              size: 14,
                                            ),
                                          ],
                                        ),
                                      ),
                                    ),
                                  ],
                                ),
                              ),
                            ),
                          ],
                        ),
                      ),
                      const SizedBox(height: 12),
                      Container(
                        width: double.infinity,
                        padding: const EdgeInsets.all(16),
                        decoration: BoxDecoration(
                          color: AppColors.cardWhite,
                          borderRadius: BorderRadius.circular(AppSpacing.radiusMd),
                        ),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              'ВРЕМЯ ПРОВЕДЕНИЯ',
                              style: AppTypography.sectionCaption.copyWith(
                                color: AppColors.textMuted,
                              ),
                            ),
                            const SizedBox(height: 8),
                            Text(
                              _detailsScheduleText(event),
                              style: const TextStyle(
                                fontFamily: AppTypography.fontFamily,
                                color: AppColors.textDark,
                                fontSize: 16,
                                fontWeight: FontWeight.w700,
                                height: 1.3,
                              ),
                            ),
                          ],
                        ),
                      ),
                      const SizedBox(height: 12),
                      Row(
                        children: [
                          Expanded(
                            flex: 1,
                            child: Container(
                              height: 92,
                              padding: const EdgeInsets.all(16),
                              decoration: BoxDecoration(
                                color: AppColors.cardWhite,
                                borderRadius: BorderRadius.circular(AppSpacing.radiusMd),
                              ),
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                                children: [
                                  Text(
                                    'ВОЗРАСТ',
                                    style: AppTypography.sectionCaption.copyWith(
                                      color: AppColors.textMuted,
                                    ),
                                  ),
                                  Text(
                                    event.ageRating.isEmpty ? '0+' : event.ageRating,
                                    style: const TextStyle(
                                      fontFamily: AppTypography.fontFamily,
                                      color: AppColors.textDark,
                                      fontSize: 16,
                                      fontWeight: FontWeight.w700,
                                    ),
                                  ),
                                ],
                              ),
                            ),
                          ),
                          const SizedBox(width: 12),
                          Expanded(
                            flex: 2,
                            child: Container(
                              height: 92,
                              padding: const EdgeInsets.all(16),
                              decoration: BoxDecoration(
                                color: AppColors.cardWhite,
                                borderRadius: BorderRadius.circular(AppSpacing.radiusMd),
                              ),
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                                children: [
                                  Text(
                                    'СТОИМОСТЬ (РУБ)',
                                    style: AppTypography.sectionCaption.copyWith(
                                      color: AppColors.textMuted,
                                    ),
                                  ),
                                  Text(
                                    event.isFree
                                        ? 'Бесплатно'
                                        : (event.minPrice != null && event.minPrice! > 0
                                            ? '${event.minPrice}'
                                            : (priceText ?? 'Уточняется')),
                                    style: const TextStyle(
                                      fontFamily: AppTypography.fontFamily,
                                      color: AppColors.textDark,
                                      fontSize: 16,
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
                    height: isDesktop ? 380 : 280,
                    onImageTap: (url) => _openGalleryPreview(context, url),
                  ),
                if (priceText != null ||
                    (event.ticketUrl != null && event.ticketUrl!.isNotEmpty))
                  Padding(
                    padding: const EdgeInsets.fromLTRB(22, 22, 22, 8),
                    child: Row(
                      mainAxisAlignment: MainAxisAlignment.end,
                      children: [
                        if (priceText != null)
                          ClipPath(
                            clipper: const TicketClipper(notchesPerSide: 4),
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
                                  fontSize: 15,
                                  fontWeight: FontWeight.w700,
                                ),
                              ),
                            ),
                          ),
                        if (priceText != null &&
                            event.ticketUrl != null &&
                            event.ticketUrl!.isNotEmpty)
                          const SizedBox(width: 10),
                        if (event.ticketUrl != null && event.ticketUrl!.isNotEmpty)
                          PrimaryGradientButton(
                            label: 'Купить билет',
                            expand: false,
                            padding: const EdgeInsets.symmetric(horizontal: 22),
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

class _MapGridPainter extends CustomPainter {
  @override
  void paint(Canvas canvas, Size size) {
    final road = Paint()
      ..color = Colors.white.withValues(alpha: 0.22)
      ..strokeWidth = 3;
    final thin = Paint()
      ..color = Colors.white.withValues(alpha: 0.14)
      ..strokeWidth = 1.5;

    canvas.drawLine(Offset(0, size.height * 0.35), Offset(size.width, size.height * 0.28), road);
    canvas.drawLine(Offset(0, size.height * 0.78), Offset(size.width, size.height * 0.72), thin);
    canvas.drawLine(Offset(size.width * 0.28, 0), Offset(size.width * 0.32, size.height), road);
    canvas.drawLine(Offset(size.width * 0.68, 0), Offset(size.width * 0.63, size.height), thin);
    canvas.drawCircle(
      Offset(size.width * 0.36, size.height * 0.30),
      4.5,
      Paint()..color = const Color(0xFF1D2C50),
    );
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}
