import 'dart:async';
import 'dart:ui';
import 'package:cached_network_image/cached_network_image.dart';
import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:url_launcher/url_launcher.dart';
import 'package:video_player/video_player.dart';
import '../../core/theme/app_theme.dart';
import '../../core/utils/scroll_bus.dart';
import '../../core/widgets/main_shell.dart';
import '../../data/models/news_model.dart';
import '../../data/repositories/api_repository.dart';

class NewsScreen extends StatefulWidget {
  const NewsScreen({super.key});

  @override
  State<NewsScreen> createState() => _NewsScreenState();
}

class _NewsScreenState extends State<NewsScreen> with WidgetsBindingObserver {
  static const int _pageSize = 20;

  final ScrollController _scrollController = ScrollController();
  NewsCategory _selectedFilter = NewsCategory.all;
  int _total = 0;
  int _requestId = 0;
  bool _isLoading = false;
  bool _isLoadingMore = false;
  String? _errorText;
  List<NewsItem> _loaded = [];
  Timer? _autoRefreshTimer;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    ScrollBus.newsTop.addListener(_onScrollToTop);
    _fetchNews(reset: true);
    _autoRefreshTimer = Timer.periodic(
      const Duration(seconds: 60),
      (_) => _fetchNews(reset: true, silent: true),
    );
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) {
      _fetchNews(reset: true, silent: true);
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

  Future<void> _fetchNews({required bool reset, bool silent = false}) async {
    final currentReq = ++_requestId;
    if (!silent) {
      setState(() {
        _errorText = null;
        if (reset) {
          _isLoading = true;
        } else {
          _isLoadingMore = true;
        }
      });
    }

    try {
      final page = await ApiRepository.fetchNews(
        category: _selectedFilter,
        offset: reset ? 0 : _loaded.length,
        limit: _pageSize,
      );
      if (!mounted || currentReq != _requestId) return;
      setState(() {
        _total = page.total;
        _loaded = reset ? page.items : [..._loaded, ...page.items];
        _isLoading = false;
        _isLoadingMore = false;
      });
    } catch (_) {
      if (!mounted || currentReq != _requestId) return;
      if (!silent) {
        setState(() {
          _isLoading = false;
          _isLoadingMore = false;
          _errorText = 'Ошибка загрузки новостей. Попробуйте ещё раз.';
        });
      }
    }
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _autoRefreshTimer?.cancel();
    ScrollBus.newsTop.removeListener(_onScrollToTop);
    _scrollController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final isDesktop = AppBreakpoints.isDesktop(context);
    return RefreshIndicator(
      color: AppColors.accentCyan,
      backgroundColor: AppColors.bgDark,
      onRefresh: () => _fetchNews(reset: true),
      child: ListView(
        controller: _scrollController,
        padding: EdgeInsets.only(
          top: 10,
          bottom: isDesktop ? 0 : MediaQuery.paddingOf(context).bottom + 14,
        ),
        children: [
          ResponsiveContainer(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                if (isDesktop) ...[
                  Text('Новости', style: AppTypography.pageTitle(true)),
                  const SizedBox(height: 18),
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Row(
                        children: [
                          _buildFilterTag(NewsCategory.official, 'ОФИЦИАЛЬНЫЕ'),
                          const SizedBox(width: 8),
                          _buildFilterTag(NewsCategory.city, 'ГОРОДСКИЕ'),
                        ],
                      ),
                      PrimaryGradientButton(
                        label: 'Предложить новость',
                        iconAsset: AppIcons.news,
                        height: 36,
                        fontSize: 12,
                        iconSize: 16,
                        expand: false,
                        padding: const EdgeInsets.symmetric(horizontal: 16),
                        onTap: () => context.go('/propose'),
                      ),
                    ],
                  ),
                ] else ...[
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    crossAxisAlignment: CrossAxisAlignment.center,
                    children: [
                      Text('Новости', style: AppTypography.pageTitle(false)),
                      PrimaryGradientButton(
                        label: 'Предложить новость',
                        iconAsset: AppIcons.news,
                        height: 32,
                        fontSize: 12,
                        iconSize: 16,
                        expand: false,
                        padding: const EdgeInsets.symmetric(horizontal: 12),
                        onTap: () => context.go('/propose'),
                      ),
                    ],
                  ),
                  const SizedBox(height: 16),
                  Row(
                    children: [
                      _buildFilterTag(NewsCategory.official, 'ОФИЦИАЛЬНЫЕ'),
                      const SizedBox(width: 8),
                      _buildFilterTag(NewsCategory.city, 'ГОРОДСКИЕ'),
                    ],
                  ),
                ],
                const SizedBox(height: 16),
                if (_isLoading && _loaded.isEmpty)
                  const Padding(
                    padding: EdgeInsets.all(40),
                    child: Center(
                      child: CircularProgressIndicator(color: Colors.white),
                    ),
                  )
                else if (_loaded.isEmpty && _errorText == null)
                  Padding(
                    padding: const EdgeInsets.all(40),
                    child: Center(
                      child: Text(
                        'Новостей пока нет',
                        style: TextStyle(color: Colors.white.withValues(alpha: 0.7)),
                      ),
                    ),
                  )
                else if (isDesktop)
                  LayoutBuilder(
                    builder: (ctx, constraints) {
                      final cols = constraints.maxWidth >= 1000 ? 3 : 2;
                      final w = (constraints.maxWidth - 20 * (cols - 1)) / cols;
                      return SizedBox(
                        width: constraints.maxWidth,
                        child: Wrap(
                          alignment: WrapAlignment.start,
                          spacing: 20,
                          runSpacing: 20,
                          children: _loaded
                              .map(
                                (item) => SizedBox(
                                  width: w,
                                  child: _NewsCard(item: item, isDesktop: true),
                                ),
                              )
                              .toList(),
                        ),
                      );
                    },
                  )
                else
                  ..._loaded.map((item) => _NewsCard(item: item, isDesktop: false)),
                if (_errorText != null)
                  Padding(
                    padding: const EdgeInsets.symmetric(vertical: 16),
                    child: Column(
                      children: [
                        Text(
                          _errorText!,
                          style: const TextStyle(color: Colors.redAccent),
                        ),
                        const SizedBox(height: 10),
                        PrimaryGradientButton(
                          label: 'Повторить',
                          expand: false,
                          onTap: () => _fetchNews(reset: _loaded.isEmpty),
                        ),
                      ],
                    ),
                  )
                else if (!_isLoading && _loaded.length < _total)
                  Padding(
                    padding: const EdgeInsets.only(top: 20),
                    child: Center(
                      child: SizedBox(
                        width: isDesktop ? 278 : double.infinity,
                        child: PrimaryGradientButton(
                          label: 'Показать еще',
                          fontSize: 12,
                          loading: _isLoadingMore,
                          onTap: () => _fetchNews(reset: false),
                        ),
                      ),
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

  Widget _buildFilterTag(NewsCategory category, String label) {
    final isSelected = _selectedFilter == category;
    return InteractiveScale(
      onTap: () {
        setState(() {
          _selectedFilter = isSelected ? NewsCategory.all : category;
        });
        _fetchNews(reset: true);
      },
      child: ClipRRect(
        borderRadius: BorderRadius.circular(AppSpacing.radiusMd),
        child: AnimatedContainer(
          duration: const Duration(milliseconds: 220),
          curve: Curves.easeOutCubic,
          height: 32,
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(AppSpacing.radiusMd),
            color: isSelected
                ? AppColors.mobileNavActive
                : Colors.white.withValues(alpha: 0.04),
            border: Border.all(
              color: isSelected
                  ? Colors.white.withValues(alpha: 0.55)
                  : Colors.white.withValues(alpha: 0.35),
              width: 1,
            ),
          ),
          child: Stack(
            alignment: Alignment.center,
            children: [
              Positioned(
                bottom: -19,
                child: AnimatedOpacity(
                  opacity: isSelected ? 1.0 : 0.0,
                  duration: const Duration(milliseconds: 220),
                  curve: Curves.easeOutCubic,
                  child: ImageFiltered(
                    imageFilter: ImageFilter.blur(sigmaX: 10, sigmaY: 9),
                    child: Container(
                      width: 68,
                      height: 24,
                      decoration: BoxDecoration(
                        color: AppColors.accentCyan.withValues(alpha: 0.48),
                        borderRadius: const BorderRadius.all(
                          Radius.elliptical(68, 24),
                        ),
                      ),
                    ),
                  ),
                ),
              ),
              Padding(
                padding: const EdgeInsets.symmetric(horizontal: 16),
                child: Text(label, style: AppTypography.tagLabel),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _SourceBadge extends StatelessWidget {
  final String sourceName;
  final Color textColor;

  const _SourceBadge({
    required this.sourceName,
    this.textColor = AppColors.textDark,
  });

  @override
  Widget build(BuildContext context) {
    final letter = sourceName.isNotEmpty ? sourceName[0].toUpperCase() : 'L';
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Container(
          width: 16,
          height: 16,
          decoration: const BoxDecoration(
            color: AppColors.sourceCircle,
            shape: BoxShape.circle,
          ),
          alignment: Alignment.center,
          child: Text(
            letter,
            style: const TextStyle(
              fontFamily: AppTypography.fontFamily,
              color: Colors.white,
              fontSize: 8,
              height: 11 / 8,
              letterSpacing: 0.33,
              fontWeight: FontWeight.w400,
            ),
          ),
        ),
        const SizedBox(width: 4),
        Text(
          sourceName,
          style: TextStyle(
            fontFamily: AppTypography.fontFamily,
            color: textColor,
            fontSize: 11,
            height: 18 / 11,
            fontWeight: FontWeight.w400,
          ),
        ),
      ],
    );
  }
}

class _InlineVideoBox extends StatefulWidget {
  final String videoUrl;
  final String? coverUrl;
  final double height;

  const _InlineVideoBox({
    required this.videoUrl,
    this.coverUrl,
    this.height = 156,
  });

  @override
  State<_InlineVideoBox> createState() => _InlineVideoBoxState();
}

class _InlineVideoBoxState extends State<_InlineVideoBox> {
  VideoPlayerController? _controller;
  bool _initialized = false;
  bool _failed = false;

  @override
  void initState() {
    super.initState();
    final videoUri = AppFormatters.tryParseHttpUri(widget.videoUrl);
    if (videoUri == null) {
      _failed = true;
      return;
    }
    _controller = VideoPlayerController.networkUrl(videoUri)
      ..setLooping(true)
      ..initialize().then((_) {
        if (!mounted) return;
        setState(() => _initialized = true);
      }).catchError((_) {
        if (!mounted) return;
        setState(() => _failed = true);
      });
  }

  @override
  void dispose() {
    _controller?.dispose();
    super.dispose();
  }

  void _togglePlay() {
    if (!_initialized || _controller == null) return;
    setState(() {
      _controller!.value.isPlaying ? _controller!.pause() : _controller!.play();
    });
  }

  @override
  Widget build(BuildContext context) {
    if (_failed) {
      if (widget.coverUrl != null && widget.coverUrl!.isNotEmpty) {
        return SizedBox(
          height: widget.height,
          width: double.infinity,
          child: CachedNetworkImage(
            imageUrl: widget.coverUrl!,
            fit: BoxFit.cover,
            errorWidget: (_, _, _) => const SizedBox.shrink(),
          ),
        );
      }
      return const SizedBox.shrink();
    }
    return GestureDetector(
      onTap: _togglePlay,
      child: Container(
        height: widget.height,
        width: double.infinity,
        color: Colors.black,
        child: Stack(
          alignment: Alignment.center,
          children: [
            if (_initialized && _controller != null)
              FittedBox(
                fit: BoxFit.cover,
                child: SizedBox(
                  width: _controller!.value.size.width,
                  height: _controller!.value.size.height,
                  child: VideoPlayer(_controller!),
                ),
              )
            else if (widget.coverUrl != null && widget.coverUrl!.isNotEmpty)
              CachedNetworkImage(
                imageUrl: widget.coverUrl!,
                width: double.infinity,
                height: widget.height,
                fit: BoxFit.cover,
                errorWidget: (_, _, _) => const SizedBox.shrink(),
              )
            else
              const CircularProgressIndicator(color: Colors.white),
            if (!_initialized || !(_controller?.value.isPlaying ?? false))
              Container(
                padding: const EdgeInsets.all(12),
                decoration: const BoxDecoration(
                  color: Colors.black54,
                  shape: BoxShape.circle,
                ),
                child: const Icon(Icons.play_arrow, color: Colors.white, size: 32),
              ),
          ],
        ),
      ),
    );
  }
}

bool _shouldShowSource(String externalUrl, String sourceDomain) {
  if (externalUrl.trim().isEmpty || sourceDomain.trim().isEmpty) return false;
  final lower = sourceDomain.toLowerCase();
  if (lower.contains('t.me') || lower.contains('telegram')) return false;
  return true;
}

class _NewsCard extends StatelessWidget {
  final NewsItem item;
  final bool isDesktop;

  const _NewsCard({required this.item, required this.isDesktop});

  Widget _desktopNewsPlaceholder(double mediaRadius) {
    return Container(
      height: 200,
      width: double.infinity,
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(mediaRadius),
        gradient: const LinearGradient(
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
          colors: [Color(0xFF2B4B82), Color(0xFF1A2A52)],
        ),
      ),
      alignment: Alignment.center,
      child: Image.asset(
        AppIcons.logoYaPng,
        width: 56,
        height: 56,
        fit: BoxFit.contain,
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final hasVideo = item.videoUrl != null && item.videoUrl!.isNotEmpty;
    final hasCover = item.coverUrl != null && item.coverUrl!.isNotEmpty;
    final cardRadius = isDesktop ? AppSpacing.radiusLg : AppSpacing.radiusMd;
    final mediaRadius = isDesktop ? AppSpacing.radiusMd : AppSpacing.radiusSm;
    final sourceDomain = AppFormatters.extractSourceDomain(item.externalUrl);
    final showSource = _shouldShowSource(item.externalUrl, sourceDomain);
    final dateText = AppFormatters.formatNewsDateLabel(item.publishedAtLabel);

    return Padding(
      padding: EdgeInsets.only(bottom: isDesktop ? 0 : 8),
      child: InteractiveScale(
        onTap: () => context.push('/news/detail', extra: item),
        child: Container(
          height: isDesktop ? 356 : null,
          decoration: BoxDecoration(
            color: AppColors.surfaceIce.withValues(alpha: 0.20),
            borderRadius: BorderRadius.circular(cardRadius),
            border: Border.all(
              color: Colors.white.withValues(alpha: 0.16),
              width: 1,
            ),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              if (hasVideo)
                Padding(
                  padding: const EdgeInsets.fromLTRB(8, 10, 8, 0),
                  child: ClipRRect(
                    borderRadius: BorderRadius.circular(mediaRadius),
                    child: _InlineVideoBox(
                      videoUrl: item.videoUrl!,
                      coverUrl: item.coverUrl,
                      height: isDesktop ? 200 : 156,
                    ),
                  ),
                )
              else if (hasCover)
                Padding(
                  padding: const EdgeInsets.fromLTRB(8, 10, 8, 0),
                  child: ClipRRect(
                    borderRadius: BorderRadius.circular(mediaRadius),
                    child: CachedNetworkImage(
                      imageUrl: item.coverUrl!,
                      height: isDesktop ? 200 : 156,
                      width: double.infinity,
                      fit: BoxFit.cover,
                      filterQuality: FilterQuality.high,
                      errorWidget: (_, _, _) => isDesktop
                          ? _desktopNewsPlaceholder(mediaRadius)
                          : const SizedBox.shrink(),
                    ),
                  ),
                )
              else if (isDesktop)
                Padding(
                  padding: const EdgeInsets.fromLTRB(8, 10, 8, 0),
                  child: _desktopNewsPlaceholder(mediaRadius),
                ),
              if (isDesktop)
                Expanded(
                  child: Padding(
                    padding: const EdgeInsets.fromLTRB(23, 14, 23, 18),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Text(
                          item.title,
                          maxLines: 2,
                          overflow: TextOverflow.ellipsis,
                          style: AppTypography.cardTitle(
                            true,
                            color: Colors.white,
                          ),
                        ),
                        Wrap(
                          spacing: 8,
                          runSpacing: 6,
                          crossAxisAlignment: WrapCrossAlignment.center,
                          children: [
                            if (showSource)
                              _SourceBadge(
                                sourceName: sourceDomain,
                                textColor: Colors.white,
                              ),
                            if (dateText.isNotEmpty)
                              Container(
                                height: 22,
                                padding: const EdgeInsets.symmetric(horizontal: 5),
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
                                      size: 12,
                                      color: Colors.white,
                                    ),
                                    const SizedBox(width: 6),
                                    Text(
                                      dateText,
                                      style: const TextStyle(
                                        fontFamily: AppTypography.fontFamily,
                                        fontSize: 8,
                                        height: 12 / 8,
                                        letterSpacing: 0.4,
                                        color: Colors.white,
                                        fontWeight: FontWeight.w400,
                                      ),
                                    ),
                                  ],
                                ),
                              ),
                          ],
                        ),
                      ],
                    ),
                  ),
                )
              else
                Padding(
                  padding: const EdgeInsets.fromLTRB(23, 14, 23, 18),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        item.title,
                        maxLines: 2,
                        overflow: TextOverflow.ellipsis,
                        style: AppTypography.cardTitle(
                          false,
                          color: Colors.white,
                        ),
                      ),
                      const SizedBox(height: 20),
                      Wrap(
                        spacing: 8,
                        runSpacing: 6,
                        crossAxisAlignment: WrapCrossAlignment.center,
                        children: [
                          if (showSource)
                            _SourceBadge(
                              sourceName: sourceDomain,
                              textColor: Colors.white,
                            ),
                          if (dateText.isNotEmpty)
                            Container(
                              height: 22,
                              padding: const EdgeInsets.symmetric(horizontal: 5),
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
                                    size: 12,
                                    color: Colors.white,
                                  ),
                                  const SizedBox(width: 6),
                                  Text(
                                    dateText,
                                    style: const TextStyle(
                                      fontFamily: AppTypography.fontFamily,
                                      fontSize: 8,
                                      height: 12 / 8,
                                      letterSpacing: 0.4,
                                      color: Colors.white,
                                      fontWeight: FontWeight.w400,
                                    ),
                                  ),
                                ],
                              ),
                            ),
                        ],
                      ),
                    ],
                  ),
                ),
            ],
          ),
        ),
      ),
    );
  }
}

class NewsDetailScreen extends StatelessWidget {
  final NewsItem item;
  const NewsDetailScreen({super.key, required this.item});

  List<Widget> _buildArticleParagraphs(String raw) {
    final parts = raw
        .split(RegExp(r'\n\s*\n'))
        .map((e) => e.trim())
        .where((e) => e.isNotEmpty)
        .toList();
    if (parts.isEmpty) return const [];
    if (parts.length == 1) {
      return [Text(parts.first, style: AppTypography.body)];
    }
    return [
      Text(
        parts.first,
        style: const TextStyle(
          fontFamily: AppTypography.fontFamily,
          color: AppColors.textDark,
          fontSize: 16,
          height: 24 / 16,
          fontWeight: FontWeight.w600,
        ),
      ),
      for (final p in parts.skip(1)) ...[
        const SizedBox(height: 16),
        Text(p, style: AppTypography.body),
      ],
    ];
  }

  @override
  Widget build(BuildContext context) {
    final isDesktop = AppBreakpoints.isDesktop(context);
    final hasVideo = item.videoUrl != null && item.videoUrl!.isNotEmpty;
    final hasCover = item.coverUrl != null && item.coverUrl!.isNotEmpty;
    final sourceDomain = AppFormatters.extractSourceDomain(item.externalUrl);
    final showSource = _shouldShowSource(item.externalUrl, sourceDomain);
    final dateText = AppFormatters.formatNewsDateLabel(item.publishedAtLabel);
    final sliderImages = item.galleryUrls.isNotEmpty
        ? item.galleryUrls
        : [if (hasCover) item.coverUrl!];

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
                label: 'Новости',
                onTap: () => Navigator.of(context).pop(),
              ),
            ),
          ),
          const SizedBox(height: 16),
          ResponsiveContainer(
            padding: isDesktop ? null : EdgeInsets.zero,
            child: Column(
              children: [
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
                    borderRadius: sliderImages.isNotEmpty
                        ? const BorderRadius.vertical(top: Radius.circular(24))
                        : BorderRadius.circular(24),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        children: [
                          if (showSource) ...[
                            _SourceBadge(sourceName: sourceDomain),
                            const SizedBox(width: 8),
                          ],
                          if (dateText.isNotEmpty) ...[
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
                                        dateText,
                                        maxLines: 1,
                                        overflow: TextOverflow.ellipsis,
                                        style: const TextStyle(
                                          fontFamily: AppTypography.fontFamily,
                                          fontSize: 8,
                                          height: 12 / 8,
                                          color: AppColors.textDark,
                                          fontWeight: FontWeight.w400,
                                        ),
                                      ),
                                    ),
                                  ],
                                ),
                              ),
                            ),
                            const SizedBox(width: 8),
                          ],
                          Container(
                            height: 22,
                            padding: const EdgeInsets.symmetric(horizontal: 9),
                            decoration: BoxDecoration(
                              color: AppColors.badgeDark,
                              borderRadius: BorderRadius.circular(AppSpacing.radiusSm),
                            ),
                            alignment: Alignment.center,
                            child: Text(
                              item.categoryLabel.toUpperCase(),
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
                        ],
                      ),
                      const SizedBox(height: 24),
                      Text(
                        item.title,
                        style: AppTypography.pageTitle(isDesktop).copyWith(
                          color: AppColors.textDark,
                        ),
                      ),
                      const SizedBox(height: 20),
                      if (hasVideo) ...[
                        ClipRRect(
                          borderRadius: BorderRadius.circular(AppSpacing.radiusMd),
                          child: _InlineVideoBox(
                            videoUrl: item.videoUrl!,
                            coverUrl: item.coverUrl,
                            height: isDesktop ? 360 : 205,
                          ),
                        ),
                        const SizedBox(height: 24),
                      ] else if (hasCover) ...[
                        ClipRRect(
                          borderRadius: BorderRadius.circular(AppSpacing.radiusMd),
                          child: CachedNetworkImage(
                            imageUrl: item.coverUrl!,
                            height: isDesktop ? 360 : 205,
                            width: double.infinity,
                            fit: BoxFit.cover,
                            filterQuality: FilterQuality.high,
                            errorWidget: (_, _, _) => const SizedBox.shrink(),
                          ),
                        ),
                        const SizedBox(height: 24),
                      ],
                      if (item.content.isNotEmpty && item.content != item.title)
                        ..._buildArticleParagraphs(item.content),
                      if (showSource) ...[
                        const SizedBox(height: 24),
                        GestureDetector(
                          onTap: () {
                            final uri = AppFormatters.tryParseHttpUri(item.externalUrl);
                            if (uri != null) {
                              launchUrl(uri, mode: LaunchMode.externalApplication);
                            }
                          },
                          child: Text(
                            sourceDomain,
                            style: const TextStyle(
                              fontFamily: AppTypography.fontFamily,
                              color: AppColors.textDark,
                              fontSize: 11,
                              height: 18 / 11,
                              fontWeight: FontWeight.w400,
                            ),
                          ),
                        ),
                      ],
                    ],
                  ),
                ),
                if (sliderImages.isNotEmpty)
                  FigmaPhotoSlider(
                    imageUrls: sliderImages,
                    height: isDesktop ? 380 : 326,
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
