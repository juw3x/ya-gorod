import 'dart:math' as math;
import 'package:cached_network_image/cached_network_image.dart';
import 'package:flutter/material.dart';
import 'package:flutter_svg/flutter_svg.dart';
import 'package:intl/intl.dart';

class AppBreakpoints {
  static const double desktop = 900;
  static bool isDesktop(BuildContext context) =>
      MediaQuery.sizeOf(context).width >= desktop;
}

class AppSpacing {
  static const double mobileSide = 22;
  static const double desktopSide = 32;
  static const double desktopMaxWidth = 1200;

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
  static const Color badgeCyanText = Color(0xFF23B8DF);
  static const Color ticketBlue = Color(0xFF84B2D2);
  static const Color ageBadgeBg = Color(0xFFCED0DF);
  static const Color timeBorder = Color(0xFFA1A4C2);
  static const Color dividerSlate = Color(0xFF6C8AA1);

  static const Color accentCyan = Color(0xFF18F0FF);
  static const Color accentBlue = Color(0xFF007EE6);

  static Color get drawerOverlay => const Color(0xFF242E46).withValues(alpha: 0.90);
  static Color get mobileNavBg => const Color(0xFF181E53).withValues(alpha: 0.14);
  static Color get mobileNavActive => const Color(0xFF060C2B).withValues(alpha: 0.24);

  static const LinearGradient pageGradient = LinearGradient(
    begin: Alignment.topCenter,
    end: Alignment.bottomCenter,
    colors: [bgTop, bgMid1, bgDark, bgMid2, bgBottom],
    stops: [0.0, 0.22, 0.52, 0.78, 1.0],
  );

  static const RadialGradient primaryButtonGradient = RadialGradient(
    center: Alignment(0.0, 1.45),
    radius: 1.55,
    colors: [
      Color(0xFF18F0FF),
      Color(0xFF14DEFB),
      Color(0xFF007EE6),
    ],
    stops: [0.0, 0.42, 1.0],
  );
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
    height: 14 / 10,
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
  static const String logoMaxWhitePng = 'assets/images/logo_max_white.png';
  static const String logoMaxDarkPng = 'assets/images/logo_max_dark.png';
}

class AppFormatters {
  static String extractSourceDomain(String url) {
    final trimmed = url.trim();
    if (trimmed.isEmpty) return 'Lenta.ru';
    final uri = Uri.tryParse(trimmed);
    var host = uri?.host.trim() ?? '';
    if (host.isEmpty) return 'Lenta.ru';
    if (host.startsWith('www.')) host = host.substring(4);
    if (host.isEmpty) return 'Lenta.ru';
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
    final iso = DateTime.tryParse(s);
    if (iso != null) {
      return formatDateWithMonthUpper(iso);
    }
    final dotMatch = RegExp(r'^(\d{1,2})\.(\d{1,2})(?:\.(\d{2,4}))?(?:[,\s]+(\d{1,2}:\d{2}))?$')
        .firstMatch(s);
    if (dotMatch != null) {
      final day = int.parse(dotMatch.group(1)!);
      final month = int.parse(dotMatch.group(2)!);
      final yearRaw = dotMatch.group(3);
      final year = yearRaw == null
          ? DateTime.now().year
          : (yearRaw.length == 2 ? 2000 + int.parse(yearRaw) : int.parse(yearRaw));
      final time = dotMatch.group(4);
      final dt = DateTime(year, month, day);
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
    this.width = 16,
    this.height = 12,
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
      ..strokeWidth = 1.35
      ..strokeCap = StrokeCap.round
      ..strokeJoin = StrokeJoin.round
      ..style = PaintingStyle.stroke;

    final midY = size.height / 2;
    canvas.drawLine(Offset(1, midY), Offset(size.width - 1, midY), paint);
    final head = size.height * 0.42;
    if (left) {
      canvas.drawLine(Offset(1, midY), Offset(1 + head, midY - head), paint);
      canvas.drawLine(Offset(1, midY), Offset(1 + head, midY + head), paint);
    } else {
      canvas.drawLine(
        Offset(size.width - 1, midY),
        Offset(size.width - 1 - head, midY - head),
        paint,
      );
      canvas.drawLine(
        Offset(size.width - 1, midY),
        Offset(size.width - 1 - head, midY + head),
        paint,
      );
    }
  }

  @override
  bool shouldRepaint(covariant _ThinArrowPainter oldDelegate) =>
      oldDelegate.left != left || oldDelegate.color != color;
}

class FigmaPillArrow extends StatelessWidget {
  final bool left;
  final double width;
  final double height;
  final Color color;
  final Color? fillColor;

  const FigmaPillArrow({
    super.key,
    this.left = false,
    this.width = 30,
    this.height = 20,
    this.color = Colors.white,
    this.fillColor,
  });

  @override
  Widget build(BuildContext context) {
    return Container(
      width: width,
      height: height,
      decoration: BoxDecoration(
        color: fillColor,
        borderRadius: BorderRadius.circular(height / 2),
        border: Border.all(color: color.withValues(alpha: 0.85), width: 1),
      ),
      alignment: Alignment.center,
      child: FigmaArrowIcon(
        left: left,
        color: color,
        width: width * 0.48,
        height: height * 0.52,
      ),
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
        padding: const EdgeInsets.symmetric(horizontal: 12),
        decoration: BoxDecoration(
          borderRadius: BorderRadius.circular(15),
          border: Border.all(color: Colors.white.withValues(alpha: 0.85), width: 1),
          color: Colors.white.withValues(alpha: 0.06),
        ),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            const FigmaArrowIcon(left: true, width: 15, height: 11),
            const SizedBox(width: 8),
            Text(
              label,
              style: const TextStyle(
                fontFamily: AppTypography.fontFamily,
                color: Colors.white,
                fontSize: 12,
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
    this.height = 260,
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

  @override
  Widget build(BuildContext context) {
    if (widget.imageUrls.isEmpty) return const SizedBox.shrink();
    final total = widget.imageUrls.length;
    final dotCount = total > 1 ? total : 3;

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
                Positioned(
                  left: 16,
                  top: 0,
                  bottom: 0,
                  child: Center(
                    child: InteractiveScale(
                      onTap: () => _step(-1),
                      child: FigmaPillArrow(
                        left: true,
                        width: 44,
                        height: 28,
                        fillColor: Colors.black.withValues(alpha: 0.22),
                      ),
                    ),
                  ),
                ),
                Positioned(
                  right: 16,
                  top: 0,
                  bottom: 0,
                  child: Center(
                    child: InteractiveScale(
                      onTap: () => _step(1),
                      child: FigmaPillArrow(
                        left: false,
                        width: 44,
                        height: 28,
                        fillColor: Colors.black.withValues(alpha: 0.22),
                      ),
                    ),
                  ),
                ),
              ],
            ),
          ),
        ),
        const SizedBox(height: 12),
        Row(
          mainAxisAlignment: MainAxisAlignment.center,
          children: List.generate(
            dotCount,
            (i) {
              final active = i == (_current % dotCount);
              return AnimatedContainer(
                duration: const Duration(milliseconds: 200),
                margin: const EdgeInsets.symmetric(horizontal: 4),
                width: 14,
                height: 8,
                decoration: BoxDecoration(
                  color: active
                      ? Colors.white
                      : const Color(0xFFACACAC).withValues(alpha: 0.35),
                  borderRadius: BorderRadius.circular(18),
                ),
              );
            },
          ),
        ),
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
    this.iconSize = 20,
    this.padding = const EdgeInsets.symmetric(horizontal: 20),
    this.expand = true,
    this.loading = false,
  });

  @override
  Widget build(BuildContext context) {
    final content = Container(
      height: height,
      padding: padding,
      decoration: BoxDecoration(
        gradient: AppColors.primaryButtonGradient,
        borderRadius: BorderRadius.circular(AppSpacing.radiusMd),
        boxShadow: [
          BoxShadow(
            color: AppColors.accentCyan.withValues(alpha: 0.25),
            blurRadius: 18,
            offset: const Offset(0, 6),
          ),
        ],
      ),
      alignment: Alignment.center,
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
                    height: 1.2,
                  ),
                ),
              ],
            ),
    );

    return InteractiveScale(
      onTap: loading ? null : onTap,
      child: content,
    );
  }
}

class AuroraBackground extends StatefulWidget {
  final Widget child;
  const AuroraBackground({super.key, required this.child});

  @override
  State<AuroraBackground> createState() => _AuroraBackgroundState();
}

class _AuroraBackgroundState extends State<AuroraBackground>
    with SingleTickerProviderStateMixin {
  late final AnimationController _controller;

  @override
  void initState() {
    super.initState();
    _controller = AnimationController(
      vsync: this,
      duration: const Duration(seconds: 18),
    )..repeat();
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return DecoratedBox(
      decoration: const BoxDecoration(gradient: AppColors.pageGradient),
      child: Stack(
        fit: StackFit.expand,
        children: [
          IgnorePointer(
            child: RepaintBoundary(
              child: AnimatedBuilder(
                animation: _controller,
                builder: (_, _) => CustomPaint(
                  painter: _AuroraPainter(_controller.value),
                ),
              ),
            ),
          ),
          widget.child,
        ],
      ),
    );
  }
}

class _AuroraPainter extends CustomPainter {
  final double progress;
  const _AuroraPainter(this.progress);

  @override
  void paint(Canvas canvas, Size size) {
    final t = progress * 2 * math.pi;
    final minDim = math.min(size.width, 900.0);

    _drawOrb(
      canvas,
      center: Offset(
        size.width * (0.54 + 0.11 * math.sin(t)),
        size.height * (0.03 + 0.025 * math.cos(t)),
      ),
      rx: minDim * 0.65,
      ry: 240,
      colors: [
        const Color(0xFF18F0FF).withValues(alpha: 0.48),
        const Color(0xFF1699FF).withValues(alpha: 0.24),
        Colors.transparent,
      ],
    );

    _drawOrb(
      canvas,
      center: Offset(
        size.width * (0.25 + 0.14 * math.cos(t * 0.85 + 1.1)),
        size.height * (0.14 + 0.035 * math.sin(t)),
      ),
      rx: minDim * 0.62,
      ry: 250,
      colors: [
        const Color(0xFF8114FF).withValues(alpha: 0.36),
        const Color(0xFF2838FF).withValues(alpha: 0.18),
        Colors.transparent,
      ],
    );

    _drawOrb(
      canvas,
      center: Offset(
        size.width * (0.74 + 0.10 * math.sin(t + 2.4)),
        size.height * (0.78 + 0.035 * math.cos(t)),
      ),
      rx: minDim * 0.58,
      ry: 230,
      colors: [
        const Color(0xFF8114FF).withValues(alpha: 0.20),
        const Color(0xFF18F0FF).withValues(alpha: 0.10),
        Colors.transparent,
      ],
    );
  }

  void _drawOrb(
    Canvas canvas, {
    required Offset center,
    required double rx,
    required double ry,
    required List<Color> colors,
  }) {
    canvas.save();
    canvas.translate(center.dx, center.dy);
    canvas.scale(1.0, ry / rx);
    final paint = Paint()
      ..shader = RadialGradient(
        colors: colors,
        stops: const [0.0, 0.48, 1.0],
      ).createShader(Rect.fromCircle(center: Offset.zero, radius: rx));
    canvas.drawCircle(Offset.zero, rx, paint);
    canvas.restore();
  }

  @override
  bool shouldRepaint(covariant _AuroraPainter oldDelegate) =>
      oldDelegate.progress != progress;
}

class TicketClipper extends CustomClipper<Path> {
  final int notchesPerSide;
  const TicketClipper({this.notchesPerSide = 3});

  @override
  Path getClip(Size size) {
    final path = Path()
      ..addRRect(
        RRect.fromRectAndRadius(Offset.zero & size, const Radius.circular(3)),
      );
    final cutouts = Path();
    final step = size.height / (notchesPerSide + 1);
    final r = (step * 0.32).clamp(1.8, 3.6);
    for (var i = 1; i <= notchesPerSide; i++) {
      final y = step * i;
      cutouts.addOval(Rect.fromCircle(center: Offset(0, y), radius: r));
      cutouts.addOval(Rect.fromCircle(center: Offset(size.width, y), radius: r));
    }
    return Path.combine(PathOperation.difference, path, cutouts);
  }

  @override
  bool shouldReclip(covariant TicketClipper oldClipper) =>
      oldClipper.notchesPerSide != notchesPerSide;
}
