import 'dart:ui';
import 'package:cached_network_image/cached_network_image.dart';
import 'package:flutter/material.dart';
import 'package:flutter_svg/flutter_svg.dart';
import 'package:intl/intl.dart' hide TextDirection;

class AppBreakpoints {
  static const double desktop = 900;
  static bool isDesktop(BuildContext context) =>
      MediaQuery.sizeOf(context).width >= desktop;
}

class AppSpacing {
  static const double mobileSide = 22;
  static const double desktopSide = 32;
  static const double desktopMaxWidth = 1372;

  static const double radiusSm = 8;
  static const double radiusMd = 16;
  static const double radiusLg = 24;

  static double side(BuildContext context) =>
      AppBreakpoints.isDesktop(context) ? desktopSide : mobileSide;
}

class AppColors {
  static const Color bgTop = Color(0xFF426FAD);
  static const Color bgMid1 = Color(0xFF273F69);
  static const Color bgDark = Color(0xFF162240);
  static const Color bgMid2 = Color(0xFF1D2C50);
  static const Color bgBottom = Color(0xFF39518C);

  static const Color surfaceIce = Color(0xFFD8E7F6);
  static const Color cardWhite = Color(0xFFFFFFFF);
  static const Color textDark = Color(0xFF000000);
  static const Color textMuted = Color(0xFF787986);

  static const Color badgeDark = Color(0xFF383850);
  static const Color sourceCircle = Color(0xFF464F63);
  static const Color ticketBlue = Color(0xFF84B2D2);
  static const Color ageBadgeBg = Color(0xFFCED0DF);
  static const Color timeBorder = Color(0xFFA1A4C2);
  static const Color dividerSlate = Color(0xFF6C8AA1);

  static const Color accentCyan = Color(0xFF18F0FF);
  static const Color accentBlue = Color(0xFF007EE6);

  static Color get drawerOverlay => const Color(0xFF242E46).withValues(alpha: 0.90);
  static Color get mobileNavBg => const Color(0xFF181E53).withValues(alpha: 0.14);
  static Color get mobileNavActive => const Color(0xFF060C2B).withValues(alpha: 0.16);

  static const LinearGradient pageGradient = LinearGradient(
    begin: Alignment.topCenter,
    end: Alignment.bottomCenter,
    colors: [bgTop, bgMid1, bgDark, bgMid2, bgBottom],
    stops: [0.0, 0.10, 0.36, 0.55, 1.0],
  );

  static const RadialGradient primaryButtonGradient = RadialGradient(
    center: Alignment(0.0, 1.15),
    radius: 1.55,
    transform: _WideButtonGradientTransform(),
    colors: [
      Color(0xFF18F0FF),
      Color(0xFF12D5FA),
      Color(0xFF069CEF),
      Color(0xFF007EE6),
    ],
    stops: [0.0, 0.18, 0.55, 1.0],
  );
}

class _WideButtonGradientTransform extends GradientTransform {
  const _WideButtonGradientTransform();

  @override
  Matrix4? transform(Rect bounds, {TextDirection? textDirection}) {
    if (bounds.height <= 0 || bounds.width <= 0) return null;
    final scaleX = (bounds.width / bounds.height) * 0.55;
    if (scaleX <= 1.0) return null;
    final cx = bounds.center.dx;
    final cy = bounds.bottom;
    return Matrix4.translationValues(cx, cy, 0.0) *
        Matrix4.diagonal3Values(scaleX, 1.0, 1.0) *
        Matrix4.translationValues(-cx, -cy, 0.0);
  }
}

class AppTypography {
  static const String fontFamily = 'OpenSans';

  static TextStyle pageTitle(bool desktop) => TextStyle(
        fontFamily: fontFamily,
        fontWeight: FontWeight.w700,
        fontSize: desktop ? 32 : 24,
        height: desktop ? 36 / 32 : 28 / 24,
        color: Colors.white,
      );

  static TextStyle cardTitle(bool desktop, {Color color = AppColors.textDark}) =>
      TextStyle(
        fontFamily: fontFamily,
        fontWeight: FontWeight.w700,
        fontSize: desktop ? 20 : 16,
        height: desktop ? 24 / 20 : 20 / 16,
        color: color,
      );

  static TextStyle cardSubtitle(bool desktop, {Color color = AppColors.textDark}) =>
      TextStyle(
        fontFamily: fontFamily,
        fontWeight: FontWeight.w400,
        fontSize: desktop ? 12 : 11,
        height: desktop ? 20 / 12 : 18 / 11,
        color: color,
      );

  static const TextStyle body = TextStyle(
    fontFamily: fontFamily,
    fontWeight: FontWeight.w400,
    fontSize: 14,
    height: 22 / 14,
    color: AppColors.textDark,
  );

  static const TextStyle menuLink = TextStyle(
    fontFamily: fontFamily,
    fontWeight: FontWeight.w400,
    fontSize: 14,
    height: 22 / 14,
    color: Colors.white,
  );

  static const TextStyle sectionCaption = TextStyle(
    fontFamily: fontFamily,
    fontWeight: FontWeight.w400,
    fontSize: 10,
    height: 12 / 10,
    letterSpacing: 0.5,
  );

  static const TextStyle detailCardCaption = TextStyle(
    fontFamily: fontFamily,
    fontWeight: FontWeight.w400,
    fontSize: 8,
    height: 12 / 8,
    letterSpacing: 0.4,
    color: AppColors.textMuted,
  );

  static const TextStyle navLabel = TextStyle(
    fontFamily: fontFamily,
    fontWeight: FontWeight.w600,
    fontSize: 10,
    height: 12 / 10,
    color: Colors.white,
  );

  static const TextStyle tagLabel = TextStyle(
    fontFamily: fontFamily,
    fontWeight: FontWeight.w400,
    fontSize: 10,
    height: 12 / 10,
    letterSpacing: 0.5,
    color: Colors.white,
  );
}

class AppTheme {
  static ThemeData get themeData => ThemeData(
        useMaterial3: true,
        fontFamily: AppTypography.fontFamily,
        scaffoldBackgroundColor: AppColors.bgDark,
        colorScheme: ColorScheme.fromSeed(
          seedColor: AppColors.accentBlue,
          primary: AppColors.accentBlue,
          secondary: AppColors.accentCyan,
        ),
        textTheme: const TextTheme().apply(fontFamily: AppTypography.fontFamily),
      );
}

class AppIcons {
  static const String home = 'assets/icons/ic_home.svg';
  static const String news = 'assets/icons/ic_news.svg';
  static const String add = 'assets/icons/ic_add.svg';
  static const String burger = 'assets/icons/ic_burger.svg';
  static const String close = 'assets/icons/ic_close.svg';
  static const String clock = 'assets/icons/ic_clock.svg';
  static const String calendar = 'assets/icons/ic_calendar.svg';
  static const String source = 'assets/icons/ic_source.svg';
  static const String warning = 'assets/icons/ic_warning.svg';
  static const String logoMy = 'assets/icons/logo_my.svg';

  static const String logoYaPng = 'assets/images/logo_ya.png';
  static const String auroraTopPng = 'assets/images/aurora_top.png';
  static const String downloadAppPng = 'assets/images/ic_download_app.png';
  static const String logoMaxWhitePng = 'assets/images/logo_max_white.png';

  static const String apkDownloadUrl =
      'https://github.com/juw3x/ya-gorod/releases/latest/download/Ya-Gorod.apk';
  static const String logoMaxDarkPng = 'assets/images/logo_max_dark.png';
  static const String eventMapBgPng = 'assets/images/event_map_bg.png';

  static const List<String> adBanners = [
    'assets/images/ad_banner_1.png',
    'assets/images/ad_banner_2.png',
    'assets/images/ad_banner_3.png',
  ];

  static const List<String> storyFallbacks = [
    'assets/images/story_1.png',
    'assets/images/story_2.png',
    'assets/images/story_3.png',
    'assets/images/story_4.png',
    'assets/images/story_5.png',
    'assets/images/story_6.png',
  ];
}

class AppFormatters {
  static Uri? tryParseHttpUri(String? url) {
    final trimmed = url?.trim() ?? '';
    if (trimmed.isEmpty) return null;
    final uri = Uri.tryParse(trimmed);
    if (uri == null ||
        !(uri.scheme == 'http' || uri.scheme == 'https') ||
        uri.host.isEmpty) {
      return null;
    }
    return uri;
  }

  static String extractSourceDomain(String url) {
    final uri = tryParseHttpUri(url);
    var host = uri?.host.trim() ?? '';
    if (host.isEmpty) return '';
    if (host.startsWith('www.')) host = host.substring(4);
    if (host.isEmpty) return '';
    return host[0].toUpperCase() + host.substring(1);
  }

  static String formatDateWithMonthUpper(DateTime dt, {String? timeStr}) {
    final dayMonth = DateFormat('d MMMM', 'ru').format(dt).toUpperCase();
    final time = (timeStr != null && timeStr.trim().isNotEmpty)
        ? timeStr.trim()
        : DateFormat('HH:mm', 'ru').format(dt);
    return '$dayMonth, $time';
  }

  static String formatNewsDateLabel(String raw) {
    final s = raw.trim();
    if (s.isEmpty) return '';
    final normalizedIso = s.contains(' ') && !s.contains('T')
        ? s.replaceFirst(' ', 'T')
        : s;
    final iso = DateTime.tryParse(normalizedIso);
    if (iso != null) return formatDateWithMonthUpper(iso);
    final dotMatch = RegExp(
      r'^(\d{1,2})[./](\d{1,2})(?:[./](\d{2,4}))?(?:[,\s]+(?:в\s+)?(\d{1,2}:\d{2}))?$',
      caseSensitive: false,
    ).firstMatch(s);
    if (dotMatch != null) {
      final day = int.parse(dotMatch.group(1)!);
      final month = int.parse(dotMatch.group(2)!);
      final yearRaw = dotMatch.group(3);
      final year = yearRaw == null
          ? DateTime.now().year
          : (yearRaw.length == 2
              ? 2000 + int.parse(yearRaw)
              : int.parse(yearRaw));
      final time = dotMatch.group(4);
      final dt = DateTime(year, month, day);
      if (dt.year != year || dt.month != month || dt.day != day) {
        return s.toUpperCase();
      }
      final dayMonth = DateFormat('d MMMM', 'ru').format(dt).toUpperCase();
      return time != null ? '$dayMonth, $time' : dayMonth;
    }
    return s.toUpperCase();
  }
}

class AppSvgIcon extends StatelessWidget {
  final String asset;
  final double size;
  final Color? color;

  const AppSvgIcon(
    this.asset, {
    super.key,
    this.size = 24,
    this.color,
  });

  @override
  Widget build(BuildContext context) {
    return SvgPicture.asset(
      asset,
      width: size,
      height: size,
      colorFilter: color == null
          ? null
          : ColorFilter.mode(color!, BlendMode.srcIn),
    );
  }
}

class FigmaArrowIcon extends StatelessWidget {
  final bool left;
  final Color color;
  final double width;
  final double height;

  const FigmaArrowIcon({
    super.key,
    this.left = false,
    this.color = Colors.white,
    this.width = 14.6,
    this.height = 10.3,
  });

  @override
  Widget build(BuildContext context) {
    return CustomPaint(
      size: Size(width, height),
      painter: _ThinArrowPainter(left: left, color: color),
    );
  }
}

class _ThinArrowPainter extends CustomPainter {
  final bool left;
  final Color color;
  const _ThinArrowPainter({required this.left, required this.color});

  @override
  void paint(Canvas canvas, Size size) {
    final paint = Paint()
      ..color = color
      ..strokeWidth = 1.0
      ..strokeCap = StrokeCap.round
      ..strokeJoin = StrokeJoin.round
      ..style = PaintingStyle.stroke;

    final midY = size.height / 2;
    canvas.drawLine(Offset(0.5, midY), Offset(size.width - 0.5, midY), paint);
    final headW = size.width * 0.34;
    final headH = size.height / 2;
    if (left) {
      canvas.drawLine(Offset(0.5, midY), Offset(0.5 + headW, midY - headH), paint);
      canvas.drawLine(Offset(0.5, midY), Offset(0.5 + headW, midY + headH), paint);
    } else {
      canvas.drawLine(
        Offset(size.width - 0.5, midY),
        Offset(size.width - 0.5 - headW, midY - headH),
        paint,
      );
      canvas.drawLine(
        Offset(size.width - 0.5, midY),
        Offset(size.width - 0.5 - headW, midY + headH),
        paint,
      );
    }
  }

  @override
  bool shouldRepaint(covariant _ThinArrowPainter oldDelegate) =>
      oldDelegate.left != left || oldDelegate.color != color;
}

class FigmaMenuArrowBox extends StatelessWidget {
  final bool bordered;
  const FigmaMenuArrowBox({super.key, required this.bordered});

  @override
  Widget build(BuildContext context) {
    return Container(
      width: 26,
      height: bordered ? 20.3 : 18.3,
      decoration: bordered
          ? BoxDecoration(
              borderRadius: BorderRadius.circular(8.3),
              border: Border.all(color: Colors.white, width: 1),
            )
          : null,
      alignment: Alignment.center,
      child: const FigmaArrowIcon(width: 14.6, height: 10.3),
    );
  }
}

class FigmaBackPillButton extends StatelessWidget {
  final String label;
  final VoidCallback onTap;

  const FigmaBackPillButton({
    super.key,
    required this.label,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    return InteractiveScale(
      onTap: onTap,
      child: Container(
        height: 30,
        padding: const EdgeInsets.symmetric(horizontal: 8),
        decoration: BoxDecoration(
          borderRadius: BorderRadius.circular(12),
          border: Border.all(color: Colors.white, width: 1),
        ),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            const FigmaArrowIcon(left: true, width: 18, height: 13),
            const SizedBox(width: 8),
            Text(
              label,
              style: const TextStyle(
                fontFamily: AppTypography.fontFamily,
                color: Colors.white,
                fontSize: 12,
                height: 20 / 12,
                fontWeight: FontWeight.w400,
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class FigmaPhotoSlider extends StatefulWidget {
  final List<String> imageUrls;
  final double height;
  final BorderRadius borderRadius;
  final ValueChanged<String>? onImageTap;

  const FigmaPhotoSlider({
    super.key,
    required this.imageUrls,
    this.height = 326,
    this.borderRadius = const BorderRadius.vertical(bottom: Radius.circular(24)),
    this.onImageTap,
  });

  @override
  State<FigmaPhotoSlider> createState() => _FigmaPhotoSliderState();
}

class _FigmaPhotoSliderState extends State<FigmaPhotoSlider> {
  final PageController _controller = PageController();
  int _current = 0;

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  void _step(int delta) {
    if (widget.imageUrls.length <= 1) return;
    final next = (_current + delta).clamp(0, widget.imageUrls.length - 1);
    _controller.animateToPage(
      next,
      duration: const Duration(milliseconds: 280),
      curve: Curves.easeOutCubic,
    );
  }

  Widget _sliderArrow({required bool left, required VoidCallback onTap}) {
    return InteractiveScale(
      onTap: onTap,
      child: ClipRRect(
        borderRadius: BorderRadius.circular(15),
        child: BackdropFilter(
          filter: ImageFilter.blur(sigmaX: 12, sigmaY: 12),
          child: Container(
            width: 48,
            height: 30,
            decoration: BoxDecoration(
              color: Colors.white.withValues(alpha: 0.10),
              borderRadius: BorderRadius.circular(15),
              border: Border.all(color: Colors.white, width: 1),
            ),
            alignment: Alignment.center,
            child: FigmaArrowIcon(left: left, width: 18, height: 14),
          ),
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    if (widget.imageUrls.isEmpty) return const SizedBox.shrink();
    final total = widget.imageUrls.length;
    final canSlide = total > 1;

    return Column(
      children: [
        ClipRRect(
          borderRadius: widget.borderRadius,
          child: SizedBox(
            height: widget.height,
            width: double.infinity,
            child: Stack(
              fit: StackFit.expand,
              children: [
                PageView.builder(
                  controller: _controller,
                  physics: canSlide
                      ? const PageScrollPhysics()
                      : const NeverScrollableScrollPhysics(),
                  itemCount: total,
                  onPageChanged: (i) => setState(() => _current = i),
                  itemBuilder: (_, i) {
                    final url = widget.imageUrls[i];
                    return GestureDetector(
                      onTap: widget.onImageTap != null
                          ? () => widget.onImageTap!(url)
                          : null,
                      child: CachedNetworkImage(
                        imageUrl: url,
                        fit: BoxFit.cover,
                        filterQuality: FilterQuality.high,
                        errorWidget: (_, _, _) => Container(
                          color: AppColors.badgeDark,
                          child: const Icon(
                            Icons.photo_outlined,
                            color: Colors.white54,
                            size: 40,
                          ),
                        ),
                      ),
                    );
                  },
                ),
                if (canSlide) ...[
                  Positioned(
                    left: 20,
                    top: 0,
                    bottom: 0,
                    child: Center(
                      child: _sliderArrow(left: true, onTap: () => _step(-1)),
                    ),
                  ),
                  Positioned(
                    right: 20,
                    top: 0,
                    bottom: 0,
                    child: Center(
                      child: _sliderArrow(left: false, onTap: () => _step(1)),
                    ),
                  ),
                ],
              ],
            ),
          ),
        ),
        if (canSlide) ...[
          const SizedBox(height: 8),
          Row(
            mainAxisAlignment: MainAxisAlignment.center,
            children: List.generate(
              total,
              (i) {
                final active = i == _current;
                return AnimatedContainer(
                  duration: const Duration(milliseconds: 200),
                  margin: const EdgeInsets.symmetric(horizontal: 2),
                  width: 14,
                  height: 8,
                  decoration: BoxDecoration(
                    color: active
                        ? Colors.white
                        : const Color(0xFFACACAC).withValues(alpha: 0.24),
                    borderRadius: BorderRadius.circular(18),
                  ),
                );
              },
            ),
          ),
        ],
      ],
    );
  }
}

class ResponsiveContainer extends StatelessWidget {
  final Widget child;
  final EdgeInsetsGeometry? padding;

  const ResponsiveContainer({super.key, required this.child, this.padding});

  @override
  Widget build(BuildContext context) {
    final side = AppSpacing.side(context);
    return Center(
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: AppSpacing.desktopMaxWidth),
        child: Padding(
          padding: padding ?? EdgeInsets.symmetric(horizontal: side),
          child: child,
        ),
      ),
    );
  }
}

class InteractiveScale extends StatefulWidget {
  final Widget child;
  final VoidCallback? onTap;
  final double pressedScale;
  final double hoverScale;

  const InteractiveScale({
    super.key,
    required this.child,
    this.onTap,
    this.pressedScale = 0.985,
    this.hoverScale = 1.01,
  });

  @override
  State<InteractiveScale> createState() => _InteractiveScaleState();
}

class _InteractiveScaleState extends State<InteractiveScale> {
  bool _pressed = false;
  bool _hovered = false;

  @override
  Widget build(BuildContext context) {
    final scale = _pressed
        ? widget.pressedScale
        : (_hovered ? widget.hoverScale : 1.0);

    return MouseRegion(
      cursor: widget.onTap != null
          ? SystemMouseCursors.click
          : SystemMouseCursors.basic,
      onEnter: (_) => setState(() => _hovered = true),
      onExit: (_) => setState(() {
        _hovered = false;
        _pressed = false;
      }),
      child: GestureDetector(
        behavior: HitTestBehavior.opaque,
        onTap: widget.onTap,
        onTapDown: widget.onTap != null ? (_) => setState(() => _pressed = true) : null,
        onTapUp: widget.onTap != null ? (_) => setState(() => _pressed = false) : null,
        onTapCancel: widget.onTap != null ? () => setState(() => _pressed = false) : null,
        child: AnimatedScale(
          scale: scale,
          duration: const Duration(milliseconds: 160),
          curve: Curves.easeOutCubic,
          child: widget.child,
        ),
      ),
    );
  }
}

class PrimaryGradientButton extends StatelessWidget {
  final String label;
  final String? iconAsset;
  final VoidCallback? onTap;
  final double height;
  final double fontSize;
  final double iconSize;
  final EdgeInsetsGeometry padding;
  final bool expand;
  final bool loading;

  const PrimaryGradientButton({
    super.key,
    required this.label,
    this.iconAsset,
    this.onTap,
    this.height = 48,
    this.fontSize = 14,
    this.iconSize = 16,
    this.padding = const EdgeInsets.symmetric(horizontal: 24),
    this.expand = true,
    this.loading = false,
  });

  @override
  Widget build(BuildContext context) {
    final content = ClipRRect(
      borderRadius: BorderRadius.circular(AppSpacing.radiusMd),
      child: Container(
        height: height,
        color: AppColors.accentBlue,
        child: Stack(
          alignment: Alignment.center,
          children: [
            Positioned(
              left: 0,
              right: 0,
              bottom: -height * 0.62,
              height: height * 1.05,
              child: ImageFiltered(
                imageFilter: ImageFilter.blur(sigmaX: 16, sigmaY: 14),
                child: FractionallySizedBox(
                  widthFactor: 0.62,
                  child: DecoratedBox(
                    decoration: BoxDecoration(
                      color: AppColors.accentCyan.withValues(alpha: 0.70),
                      borderRadius: const BorderRadius.all(
                        Radius.elliptical(200, 48),
                      ),
                    ),
                  ),
                ),
              ),
            ),
            Padding(
              padding: padding,
              child: loading
                  ? const SizedBox(
                      width: 20,
                      height: 20,
                      child: CircularProgressIndicator(
                        strokeWidth: 2,
                        color: Colors.white,
                      ),
                    )
                  : Row(
                      mainAxisSize: expand ? MainAxisSize.max : MainAxisSize.min,
                      mainAxisAlignment: MainAxisAlignment.center,
                      children: [
                        if (iconAsset != null) ...[
                          AppSvgIcon(iconAsset!, size: iconSize, color: Colors.white),
                          const SizedBox(width: 8),
                        ],
                        Text(
                          label,
                          style: TextStyle(
                            fontFamily: AppTypography.fontFamily,
                            color: Colors.white,
                            fontSize: fontSize,
                            fontWeight: FontWeight.w600,
                            height: 1.25,
                          ),
                        ),
                      ],
                    ),
            ),
          ],
        ),
      ),
    );

    return InteractiveScale(
      onTap: loading ? null : onTap,
      child: content,
    );
  }
}

class AuroraBackground extends StatelessWidget {
  final Widget child;
  const AuroraBackground({super.key, required this.child});

  @override
  Widget build(BuildContext context) {
    return DecoratedBox(
      decoration: const BoxDecoration(gradient: AppColors.pageGradient),
      child: Stack(
        fit: StackFit.expand,
        children: [
          Positioned(
            top: 0,
            left: 0,
            right: 0,
            child: IgnorePointer(
              child: ShaderMask(
                shaderCallback: (rect) => const LinearGradient(
                  begin: Alignment.topCenter,
                  end: Alignment.bottomCenter,
                  colors: [
                    Colors.white,
                    Colors.white,
                    Colors.transparent,
                  ],
                  stops: [0.0, 0.78, 1.0],
                ).createShader(rect),
                blendMode: BlendMode.dstIn,
                child: Image.asset(
                  AppIcons.auroraTopPng,
                  width: double.infinity,
                  fit: BoxFit.cover,
                  alignment: Alignment.topCenter,
                  filterQuality: FilterQuality.high,
                ),
              ),
            ),
          ),
          child,
        ],
      ),
    );
  }
}

class TicketClipper extends CustomClipper<Path> {
  final int notchCount;
  final double notchRadius;
  final double edgeInset;

  const TicketClipper.small()
      : notchCount = 4,
        notchRadius = 2.0,
        edgeInset = 1.0;

  const TicketClipper.large()
      : notchCount = 5,
        notchRadius = 4.0,
        edgeInset = 0.0;

  @override
  Path getClip(Size size) {
    final path = Path()..addRect(Offset.zero & size);
    final cutouts = Path();
    final span = size.height - 2 * edgeInset;
    final step = notchCount > 1 ? span / (notchCount - 1) : 0.0;
    for (var i = 0; i < notchCount; i++) {
      final y = edgeInset + step * i;
      cutouts.addOval(Rect.fromCircle(center: Offset(0, y), radius: notchRadius));
      cutouts.addOval(
        Rect.fromCircle(center: Offset(size.width, y), radius: notchRadius),
      );
    }
    return Path.combine(PathOperation.difference, path, cutouts);
  }

  @override
  bool shouldReclip(covariant TicketClipper oldClipper) =>
      oldClipper.notchCount != notchCount ||
      oldClipper.notchRadius != notchRadius ||
      oldClipper.edgeInset != edgeInset;
}
