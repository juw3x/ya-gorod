import 'dart:async';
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
        limit: 20,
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
        padding: EdgeInsets.only(top: 10, bottom: isDesktop ? 0 : 108),
        children: [
          ResponsiveContainer(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  crossAxisAlignment: CrossAxisAlignment.center,
                  children: [
                    Text('Новости', style: AppTypography.pageTitle(isDesktop)),
                    PrimaryGradientButton(
                      label: 'Предложить новость',
                      iconAsset: AppIcons.add,
                      height: 36,
                      expand: false,
                      padding: const EdgeInsets.symmetric(horizontal: 14),
                      onTap: () => context.go('/propose'),
                    ),
                  ],
                ),
                const SizedBox(height: 14),
                Wrap(
                  spacing: 8,
                  runSpacing: 8,
                  children: [
                    _buildFilterTag(NewsCategory.official, 'ОФИЦИАЛЬНЫЕ'),
                    _buildFilterTag(NewsCategory.city, 'ГОРОДСКИЕ'),
                  ],
                ),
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
                      final w = (constraints.maxWidth - 16 * (cols - 1)) / cols;
                      return Wrap(
                        spacing: 16,
                        runSpacing: 16,
                        children: _loaded
                            .map(
                              (item) => SizedBox(
                                width: w,
                                child: _NewsCard(item: item, isDesktop: true),
                              ),
                            )
                            .toList(),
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
                    padding: const EdgeInsets.only(top: 12),
                    child: PrimaryGradientButton(
                      label: 'Показать ещё',
                      loading: _isLoadingMore,
                      onTap: () => _fetchNews(reset: false),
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
          duration: const Duration(milliseconds: 200),
          curve: Curves.easeOutCubic,
          height: 32,
          padding: const EdgeInsets.symmetric(horizontal: 16),
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(AppSpacing.radiusMd),
            color: isSelected
                ? Colors.white.withValues(alpha: 0.12)
                : Colors.transparent,
            gradient: isSelected
                ? RadialGradient(
                    center: const Alignment(0, 1.4),
                    radius: 1.2,
                    colors: [
                      AppColors.accentCyan.withValues(alpha: 0.55),
                      Colors.transparent,
                    ],
                  )
                : null,
            border: Border.all(
              color: isSelected
                  ? AppColors.accentCyan
                  : Colors.white.withValues(alpha: 0.45),
              width: 1,
            ),
          ),
          alignment: Alignment.center,
          child: Text(
            label,
            style: AppTypography.tagLabel.copyWith(
              fontWeight: isSelected ? FontWeight.w600 : FontWeight.w400,
            ),
          ),
        ),
      ),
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
    this.height = 180,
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
    _controller = VideoPlayerController.networkUrl(Uri.parse(widget.videoUrl))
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

class _NewsCard extends StatelessWidget {
  final NewsItem item;
  final bool isDesktop;

  const _NewsCard({required this.item, required this.isDesktop});

  @override
  Widget build(BuildContext context) {
    final hasVideo = item.videoUrl != null && item.videoUrl!.isNotEmpty;
    final hasCover = item.coverUrl != null && item.coverUrl!.isNotEmpty;
    final cardRadius = isDesktop ? AppSpacing.radiusLg : AppSpacing.radiusMd;
    final mediaRadius = isDesktop ? AppSpacing.radiusMd : AppSpacing.radiusSm;

    return Padding(
      padding: EdgeInsets.only(bottom: isDesktop ? 0 : 10),
      child: InteractiveScale(
        onTap: () => Navigator.of(context).push(
          MaterialPageRoute(builder: (_) => _NewsDetailPage(item: item)),
        ),
        child: Container(
          padding: const EdgeInsets.all(8),
          decoration: BoxDecoration(
            color: AppColors.glassCardBg,
            borderRadius: BorderRadius.circular(cardRadius),
            border: Border.all(color: AppColors.glassCardBorder, width: 1),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              if (hasVideo)
                ClipRRect(
                  borderRadius: BorderRadius.circular(mediaRadius),
                  child: _InlineVideoBox(
                    videoUrl: item.videoUrl!,
                    coverUrl: item.coverUrl,
                    height: isDesktop ? 190 : 156,
                  ),
                )
              else if (hasCover)
                ClipRRect(
                  borderRadius: BorderRadius.circular(mediaRadius),
                  child: CachedNetworkImage(
                    imageUrl: item.coverUrl!,
                    height: isDesktop ? 190 : 156,
                    width: double.infinity,
                    fit: BoxFit.cover,
                    errorWidget: (_, _, _) => const SizedBox.shrink(),
                  ),
                ),
              Padding(
                padding: const EdgeInsets.fromLTRB(8, 14, 8, 6),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      item.title,
                      maxLines: 3,
                      overflow: TextOverflow.ellipsis,
                      style: AppTypography.cardTitle(isDesktop),
                    ),
                    const SizedBox(height: 12),
                    Wrap(
                      spacing: 8,
                      runSpacing: 6,
                      crossAxisAlignment: WrapCrossAlignment.center,
                      children: [
                        Row(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            AppSvgIcon(
                              AppIcons.source,
                              size: 14,
                              color: Colors.white.withValues(alpha: 0.72),
                            ),
                            const SizedBox(width: 4),
                            Text(
                              item.categoryLabel,
                              style: AppTypography.cardSubtitle(
                                false,
                                color: Colors.white.withValues(alpha: 0.78),
                              ),
                            ),
                          ],
                        ),
                        Container(
                          padding: const EdgeInsets.symmetric(
                            horizontal: 6,
                            vertical: 3,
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
                                size: 12,
                                color: Colors.white,
                              ),
                              const SizedBox(width: 4),
                              Text(
                                item.publishedAtLabel,
                                style: const TextStyle(
                                  fontFamily: AppTypography.fontFamily,
                                  fontSize: 10,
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

class _NewsDetailPage extends StatelessWidget {
  final NewsItem item;
  const _NewsDetailPage({required this.item});

  @override
  Widget build(BuildContext context) {
    final isDesktop = AppBreakpoints.isDesktop(context);
    final hasVideo = item.videoUrl != null && item.videoUrl!.isNotEmpty;
    final hasCover = item.coverUrl != null && item.coverUrl!.isNotEmpty;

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
                      Text('Новости', style: AppTypography.menuLink),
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
                  Wrap(
                    spacing: 8,
                    runSpacing: 6,
                    crossAxisAlignment: WrapCrossAlignment.center,
                    children: [
                      Container(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 8,
                          vertical: 4,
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
                              item.publishedAtLabel,
                              style: const TextStyle(
                                fontSize: 11,
                                color: AppColors.textDark,
                                fontWeight: FontWeight.w600,
                              ),
                            ),
                          ],
                        ),
                      ),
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
                          item.categoryLabel.toUpperCase(),
                          style: const TextStyle(
                            color: Colors.white,
                            fontSize: 10,
                            fontWeight: FontWeight.w700,
                          ),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 14),
                  Text(
                    item.title,
                    style: AppTypography.pageTitle(isDesktop).copyWith(
                      color: AppColors.textDark,
                    ),
                  ),
                  const SizedBox(height: 16),
                  if (hasVideo) ...[
                    ClipRRect(
                      borderRadius: BorderRadius.circular(AppSpacing.radiusMd),
                      child: _InlineVideoBox(
                        videoUrl: item.videoUrl!,
                        coverUrl: item.coverUrl,
                        height: isDesktop ? 360 : 220,
                      ),
                    ),
                    const SizedBox(height: 18),
                  ] else if (hasCover) ...[
                    ClipRRect(
                      borderRadius: BorderRadius.circular(AppSpacing.radiusMd),
                      child: CachedNetworkImage(
                        imageUrl: item.coverUrl!,
                        width: double.infinity,
                        fit: BoxFit.cover,
                        errorWidget: (_, _, _) => const SizedBox.shrink(),
                      ),
                    ),
                    const SizedBox(height: 18),
                  ],
                  if (item.content.isNotEmpty && item.content != item.title)
                    Text(item.content, style: AppTypography.body),
                  if (item.externalUrl.isNotEmpty) ...[
                    const SizedBox(height: 24),
                    PrimaryGradientButton(
                      label: 'Открыть источник',
                      iconAsset: AppIcons.source,
                      expand: !isDesktop,
                      onTap: () => launchUrl(
                        Uri.parse(item.externalUrl),
                        mode: LaunchMode.externalApplication,
                      ),
                    ),
                  ],
                ],
              ),
            ),
          ),
          if (isDesktop) const DesktopFooter(),
        ],
      ),
    );
  }
}
