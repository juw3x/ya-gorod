import 'dart:async';
import 'package:cached_network_image/cached_network_image.dart';
import 'package:flutter/material.dart';
import 'package:url_launcher/url_launcher.dart';
import '../../../core/theme/app_theme.dart';
import '../../../data/models/home_models.dart';

class BannerSlider extends StatefulWidget {
  final List<BannerItem> banners;
  const BannerSlider({super.key, required this.banners});

  @override
  State<BannerSlider> createState() => _BannerSliderState();
}

class _BannerSliderState extends State<BannerSlider> {
  late final PageController _controller;
  Timer? _timer;
  int _current = 0;

  static const _fallbackGradients = [
    [Color(0xFF1A254B), Color(0xFF283C74)],
    [Color(0xFF009E84), Color(0xFF00B294)],
    [Color(0xFF24346B), Color(0xFF3E5BA9)],
  ];

  @override
  void initState() {
    super.initState();
    _controller = PageController(viewportFraction: 0.90);
    _startTimer();
  }

  @override
  void didUpdateWidget(covariant BannerSlider oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (widget.banners.length != oldWidget.banners.length) {
      if (widget.banners.isEmpty) {
        _current = 0;
        _timer?.cancel();
      } else {
        if (_current >= widget.banners.length) {
          _current = widget.banners.length - 1;
          if (_controller.hasClients) {
            _controller.jumpToPage(_current);
          }
        }
        _startTimer();
      }
    }
  }

  void _startTimer() {
    _timer?.cancel();
    if (widget.banners.length <= 1) return;
    _timer = Timer.periodic(const Duration(seconds: 4), (_) {
      if (!mounted || !_controller.hasClients) return;
      final next = (_current + 1) % widget.banners.length;
      _controller.animateToPage(
        next,
        duration: const Duration(milliseconds: 380),
        curve: Curves.easeOutCubic,
      );
    });
  }

  void _goToPage(int index) {
    _controller.animateToPage(
      index,
      duration: const Duration(milliseconds: 300),
      curve: Curves.easeOutCubic,
    );
    _startTimer();
  }

  @override
  void dispose() {
    _timer?.cancel();
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    if (widget.banners.isEmpty) return const SizedBox.shrink();
    final isDesktop = AppBreakpoints.isDesktop(context);
    final total = widget.banners.length;

    final sliderBody = Column(
      children: [
        SizedBox(
          height: isDesktop ? 302 : 192,
          child: PageView.builder(
            controller: _controller,
            padEnds: false,
            itemCount: total,
            onPageChanged: (i) {
              setState(() => _current = i);
              _startTimer();
            },
            itemBuilder: (context, index) {
              final banner = widget.banners[index];
              final targetUri = AppFormatters.tryParseHttpUri(banner.targetUrl);
              final colors =
                  _fallbackGradients[index % _fallbackGradients.length];
              final isFirst = index == 0;
              final isLast = index == total - 1;
              final side = AppSpacing.side(context);

              return Padding(
                padding: EdgeInsets.only(
                  left: isDesktop ? (isFirst ? 0 : 8) : (isFirst ? side : 4),
                  right: isDesktop ? (isLast ? 0 : 8) : (isLast ? side : 4),
                ),
                child: InteractiveScale(
                  onTap: targetUri == null
                      ? null
                      : () => launchUrl(
                            targetUri,
                            mode: LaunchMode.externalApplication,
                          ),
                  child: ClipRRect(
                    borderRadius: BorderRadius.circular(AppSpacing.radiusMd),
                    child: Container(
                      decoration: BoxDecoration(
                        gradient: LinearGradient(
                          colors: colors,
                          begin: Alignment.topLeft,
                          end: Alignment.bottomRight,
                        ),
                      ),
                      child: Stack(
                        fit: StackFit.expand,
                        children: [
                          if (banner.imageUrl != null &&
                              banner.imageUrl!.isNotEmpty)
                            CachedNetworkImage(
                              imageUrl: banner.imageUrl!,
                              fit: BoxFit.cover,
                              filterQuality: FilterQuality.high,
                              errorWidget: (_, _, _) => const SizedBox.shrink(),
                            ),
                          DecoratedBox(
                            decoration: BoxDecoration(
                              gradient: LinearGradient(
                                begin: Alignment.centerLeft,
                                end: Alignment.centerRight,
                                colors: [
                                  const Color(0xFF0E1635).withValues(alpha: 0.86),
                                  const Color(0xFF0E1635).withValues(alpha: 0.45),
                                  Colors.transparent,
                                ],
                                stops: const [0.0, 0.58, 1.0],
                              ),
                            ),
                          ),
                          Padding(
                            padding: EdgeInsets.fromLTRB(
                              isDesktop ? 40 : 24,
                              16,
                              isDesktop ? 40 : 24,
                              20,
                            ),
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Container(
                                  padding: const EdgeInsets.symmetric(
                                    horizontal: 9,
                                    vertical: 5,
                                  ),
                                  decoration: BoxDecoration(
                                    color: const Color(0xFF090827)
                                        .withValues(alpha: 0.80),
                                    borderRadius: BorderRadius.circular(
                                      AppSpacing.radiusSm,
                                    ),
                                  ),
                                  child: const Text(
                                    'АФИША',
                                    style: TextStyle(
                                      fontFamily: AppTypography.fontFamily,
                                      color: AppColors.accentCyan,
                                      fontSize: 8,
                                      height: 11 / 8,
                                      letterSpacing: 0.4,
                                      fontWeight: FontWeight.w400,
                                    ),
                                  ),
                                ),
                                const Spacer(),
                                ConstrainedBox(
                                  constraints: BoxConstraints(
                                    maxWidth: isDesktop ? 460 : 248,
                                  ),
                                  child: Column(
                                    crossAxisAlignment:
                                        CrossAxisAlignment.start,
                                    children: [
                                      Text(
                                        banner.title,
                                        maxLines: 2,
                                        overflow: TextOverflow.ellipsis,
                                        style: TextStyle(
                                          fontFamily: AppTypography.fontFamily,
                                          color: Colors.white,
                                          fontSize: isDesktop ? 28 : 18,
                                          height: 1.22,
                                          fontWeight: FontWeight.w700,
                                        ),
                                      ),
                                      if (banner.subtitle.trim().isNotEmpty) ...[
                                        const SizedBox(height: 8),
                                        Text(
                                          banner.subtitle,
                                          maxLines: 2,
                                          overflow: TextOverflow.ellipsis,
                                          style: TextStyle(
                                            fontFamily:
                                                AppTypography.fontFamily,
                                            color: Colors.white
                                                .withValues(alpha: 0.92),
                                            fontSize: isDesktop ? 16 : 14,
                                            height: 22 / 14,
                                            fontWeight: FontWeight.w400,
                                          ),
                                        ),
                                      ],
                                    ],
                                  ),
                                ),
                              ],
                            ),
                          ),
                        ],
                      ),
                    ),
                  ),
                ),
              );
            },
          ),
        ),
        if (total > 1) ...[
          const SizedBox(height: 10),
          Row(
            mainAxisAlignment: MainAxisAlignment.center,
            children: List.generate(total, (index) {
              final active = index == _current;
              return GestureDetector(
                onTap: () => _goToPage(index),
                behavior: HitTestBehavior.opaque,
                child: Padding(
                  padding: const EdgeInsets.symmetric(
                    horizontal: 2.5,
                    vertical: 4,
                  ),
                  child: AnimatedContainer(
                    duration: const Duration(milliseconds: 220),
                    curve: Curves.easeOutCubic,
                    width: active ? 18 : 12,
                    height: 8,
                    decoration: BoxDecoration(
                      color: active
                          ? Colors.white
                          : const Color(0xFFACACAC).withValues(alpha: 0.28),
                      borderRadius: BorderRadius.circular(18),
                    ),
                  ),
                ),
              );
            }),
          ),
        ],
      ],
    );
    return isDesktop ? ResponsiveContainer(child: sliderBody) : sliderBody;
  }
}
