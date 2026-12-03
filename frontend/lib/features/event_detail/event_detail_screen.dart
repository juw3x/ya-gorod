import 'package:cached_network_image/cached_network_image.dart';
import 'package:flutter/material.dart';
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

    return Scaffold(
      backgroundColor: Colors.transparent,
      body: ListView(
        padding: EdgeInsets.only(top: 6, bottom: isDesktop ? 0 : 112),
        children: [
          ResponsiveContainer(
            child: Align(
              alignment: Alignment.centerLeft,
              child: InteractiveScale(
                onTap: () => Navigator.of(context).pop(),
                child: Container(
                  padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 7),
                  decoration: BoxDecoration(
                    borderRadius: BorderRadius.circular(12),
                    border: Border.all(color: Colors.white, width: 1),
                    color: Colors.white.withValues(alpha: 0.08),
                  ),
                  child: const Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Icon(Icons.arrow_back, color: Colors.white, size: 16),
                      SizedBox(width: 6),
                      Text('К афише', style: AppTypography.menuLink),
                    ],
                  ),
                ),
              ),
            ),
          ),
          const SizedBox(height: 14),
          ResponsiveContainer(
            padding: isDesktop ? null : EdgeInsets.zero,
            child: Container(
              padding: EdgeInsets.fromLTRB(
                isDesktop ? 40 : 22,
                isDesktop ? 32 : 20,
                isDesktop ? 40 : 22,
                28,
              ),
              decoration: BoxDecoration(
                color: AppColors.surfaceIce,
                borderRadius: BorderRadius.circular(AppSpacing.radiusLg),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  if (event.coverUrl != null && event.coverUrl!.isNotEmpty) ...[
                    ClipRRect(
                      borderRadius: BorderRadius.circular(AppSpacing.radiusMd),
                      child: CachedNetworkImage(
                        imageUrl: event.coverUrl!,
                        height: isDesktop ? 380 : 240,
                        width: double.infinity,
                        fit: BoxFit.cover,
                        errorWidget: (_, _, _) => const SizedBox.shrink(),
                      ),
                    ),
                    const SizedBox(height: 16),
                  ],
                  if (event.galleryUrls.isNotEmpty) ...[
                    SizedBox(
                      height: 84,
                      child: ListView.separated(
                        scrollDirection: Axis.horizontal,
                        itemCount: event.galleryUrls.length,
                        separatorBuilder: (_, _) => const SizedBox(width: 8),
                        itemBuilder: (ctx, i) => InteractiveScale(
                          onTap: () => _openGalleryPreview(ctx, event.galleryUrls[i]),
                          child: ClipRRect(
                            borderRadius: BorderRadius.circular(12),
                            child: CachedNetworkImage(
                              imageUrl: event.galleryUrls[i],
                              width: 112,
                              height: 84,
                              fit: BoxFit.cover,
                              errorWidget: (_, _, _) => Container(
                                width: 112,
                                color: AppColors.ageBadgeBg,
                                child: const Icon(Icons.photo, color: AppColors.textMuted),
                              ),
                            ),
                          ),
                        ),
                      ),
                    ),
                    const SizedBox(height: 16),
                  ],
                  Wrap(
                    spacing: 8,
                    runSpacing: 8,
                    crossAxisAlignment: WrapCrossAlignment.center,
                    children: [
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
                        decoration: BoxDecoration(
                          color: AppColors.badgeDark,
                          borderRadius: BorderRadius.circular(AppSpacing.radiusSm),
                        ),
                        child: Text(
                          event.category.toUpperCase(),
                          style: const TextStyle(
                            fontFamily: AppTypography.fontFamily,
                            color: Color(0xFF7FD0EC),
                            fontSize: 10,
                            fontWeight: FontWeight.w700,
                            letterSpacing: 0.4,
                          ),
                        ),
                      ),
                      if (event.ageRating.isNotEmpty)
                        Container(
                          padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 5),
                          decoration: BoxDecoration(
                            color: AppColors.ageBadgeBg,
                            borderRadius: BorderRadius.circular(AppSpacing.radiusSm),
                          ),
                          child: Text(
                            event.ageRating,
                            style: const TextStyle(
                              fontFamily: AppTypography.fontFamily,
                              color: AppColors.badgeDark,
                              fontSize: 11,
                              fontWeight: FontWeight.w600,
                            ),
                          ),
                        ),
                    ],
                  ),
                  const SizedBox(height: 12),
                  Text(
                    event.title,
                    style: AppTypography.pageTitle(isDesktop).copyWith(
                      color: AppColors.textDark,
                    ),
                  ),
                  const SizedBox(height: 16),
                  if (priceText != null || event.ticketUrl != null) ...[
                    Wrap(
                      spacing: 12,
                      runSpacing: 10,
                      crossAxisAlignment: WrapCrossAlignment.center,
                      children: [
                        if (priceText != null)
                          ClipPath(
                            clipper: const TicketClipper(),
                            child: Container(
                              height: 48,
                              padding: const EdgeInsets.symmetric(horizontal: 18),
                              color: AppColors.ticketBlue,
                              alignment: Alignment.center,
                              child: Text(
                                priceText,
                                style: const TextStyle(
                                  fontFamily: AppTypography.fontFamily,
                                  color: Colors.white,
                                  fontSize: 15,
                                  fontWeight: FontWeight.w700,
                                ),
                              ),
                            ),
                          ),
                        if (event.ticketUrl != null && event.ticketUrl!.isNotEmpty)
                          PrimaryGradientButton(
                            label: 'Купить билет',
                            iconAsset: AppIcons.source,
                            expand: false,
                            onTap: () => launchUrl(
                              Uri.parse(event.ticketUrl!),
                              mode: LaunchMode.externalApplication,
                            ),
                          ),
                      ],
                    ),
                    const SizedBox(height: 20),
                  ],
                  if (_videoController != null && _videoController!.value.isInitialized) ...[
                    const Text(
                      'Видео-анонс',
                      style: TextStyle(
                        fontFamily: AppTypography.fontFamily,
                        color: AppColors.textDark,
                        fontSize: 18,
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                    const SizedBox(height: 10),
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
                    const SizedBox(height: 20),
                  ],
                  const Text(
                    'Подробности',
                    style: TextStyle(
                      fontFamily: AppTypography.fontFamily,
                      color: AppColors.textDark,
                      fontSize: 18,
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                  const SizedBox(height: 10),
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
                        ..._buildScheduleWidgets(event),
                        if (event.description.isNotEmpty) ...[
                          const SizedBox(height: 12),
                          const Divider(height: 1, color: AppColors.surfaceIce),
                          const SizedBox(height: 12),
                          Text(event.description, style: AppTypography.body),
                        ],
                      ],
                    ),
                  ),
                  const SizedBox(height: 14),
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
                            style: AppTypography.body.copyWith(
                              color: AppColors.textMuted,
                            ),
                          ),
                        ],
                        if (event.mapUrl != null && event.mapUrl!.isNotEmpty) ...[
                          const SizedBox(height: 12),
                          InteractiveScale(
                            onTap: () => launchUrl(
                              Uri.parse(event.mapUrl!),
                              mode: LaunchMode.externalApplication,
                            ),
                            child: const Row(
                              mainAxisSize: MainAxisSize.min,
                              children: [
                                Text(
                                  'Открыть на карте',
                                  style: TextStyle(
                                    fontFamily: AppTypography.fontFamily,
                                    color: AppColors.accentBlue,
                                    fontWeight: FontWeight.w600,
                                    fontSize: 14,
                                  ),
                                ),
                                SizedBox(width: 6),
                                AppSvgIcon(
                                  AppIcons.source,
                                  size: 16,
                                  color: AppColors.accentBlue,
                                ),
                              ],
                            ),
                          ),
                        ],
                      ],
                    ),
                  ),
                ],
              ),
            ),
          ),
          if (isDesktop) const DesktopFooter(),
        ],
      ),
    );
  }

  List<Widget> _buildScheduleWidgets(EventModel event) {
    if (event.scheduleType == ScheduleType.period &&
        event.periodStart != null &&
        event.periodEnd != null) {
      final start = NoyabrskTime.formatAfishaDate(event.periodStart!);
      final end = NoyabrskTime.formatAfishaDate(event.periodEnd!);
      return [
        Row(
          children: [
            const AppSvgIcon(AppIcons.calendar, size: 18, color: AppColors.badgeDark),
            const SizedBox(width: 8),
            Expanded(
              child: Text(
                '$start — $end',
                style: AppTypography.body.copyWith(fontWeight: FontWeight.w600),
              ),
            ),
          ],
        ),
      ];
    }

    return event.sessions.map((s) {
      final dateStr = NoyabrskTime.formatAfishaDate(s.date);
      final timeStr = s.startTime == null
          ? 'Время уточняется'
          : (s.endTime != null ? '${s.startTime} – ${s.endTime}' : s.startTime!);
      return Padding(
        padding: const EdgeInsets.only(bottom: 6),
        child: Row(
          children: [
            const AppSvgIcon(AppIcons.calendar, size: 18, color: AppColors.badgeDark),
            const SizedBox(width: 8),
            Expanded(
              child: Text(
                '$dateStr • $timeStr',
                style: AppTypography.body.copyWith(fontWeight: FontWeight.w600),
              ),
            ),
          ],
        ),
      );
    }).toList();
  }
}
