import 'package:cached_network_image/cached_network_image.dart';
import 'package:flutter/material.dart';
import 'package:video_player/video_player.dart';
import '../../../core/theme/app_theme.dart';
import '../../../data/models/home_models.dart';

class _TopicGroup {
  final String title;
  final List<StoryItem> items;
  final String? fallbackAsset;

  const _TopicGroup({
    required this.title,
    required this.items,
    this.fallbackAsset,
  });
}

class StoriesSection extends StatelessWidget {
  final List<StoryItem> stories;
  const StoriesSection({super.key, required this.stories});

  static const _defaultTopics = [
    'Глава города',
    'Выходные',
    'Культура',
    'Спорт',
    'Семья',
    'Инфраструктура',
  ];

  static const _topicKeywords = <int, List<String>>{
    0: ['глава', 'мэр', 'романов', 'администрац', 'губернатор', 'власт', 'наград', 'админ'],
    2: ['культур', 'театр', 'музей', 'выставк', 'библиотек', 'музык', 'искусств', 'спектакл', 'поэз', 'дши', 'цкис', 'рисован', 'вязани', 'арт'],
    3: ['спорт', 'матч', 'турнир', 'лыж', 'хокке', 'футбол', 'соревнован', 'бег', 'трениров', 'фитнес'],
    4: ['сем', 'дет', 'школ', 'мастер-класс', 'родител', 'малыш', 'ребен', 'ребён', 'сад'],
    5: ['инфраструктур', 'дорог', 'благоустройств', 'жкх', 'транспорт', 'стройк', 'парк', 'ремонт', 'автобус', 'снег', 'термометр', 'погод', 'цгб', 'полиц', 'крови', 'городск'],
    1: ['выходн', 'афиш', 'праздн', 'прогулк', 'фестивал', 'концерт', 'кино', 'ярмарк', 'отдых', 'приют', 'животн'],
  };

  int _classifyStoryTopic(StoryItem story) {
    final titleLower = story.title.trim().toLowerCase();
    for (var i = 0; i < _defaultTopics.length; i++) {
      if (titleLower == _defaultTopics[i].toLowerCase()) {
        return i;
      }
    }
    final text = '$titleLower ${(story.description ?? '').toLowerCase()}';
    for (final entry in _topicKeywords.entries) {
      for (final kw in entry.value) {
        if (text.contains(kw)) return entry.key;
      }
    }
    return 1; // Default to «Выходные» so no live story is lost
  }

  List<_TopicGroup> _buildGroups(List<StoryItem> list) {
    final buckets = List.generate(_defaultTopics.length, (_) => <StoryItem>[]);
    final seenIds = <String>{};
    final seenMedia = <String>{};
    final seenText = <String>{};

    for (final s in list) {
      final idKey = s.id.replaceFirst(RegExp(r'^news_'), '').trim();
      final mediaKey = (s.mediaUrl ?? s.previewUrl ?? '').trim();
      final rawText = (s.description ?? s.title).trim().toLowerCase();
      final textKey = rawText.length > 60 ? rawText.substring(0, 60) : rawText;

      if (idKey.isNotEmpty && seenIds.contains(idKey)) continue;
      if (mediaKey.isNotEmpty && seenMedia.contains(mediaKey)) continue;
      if (textKey.isNotEmpty && seenText.contains(textKey)) continue;

      if (idKey.isNotEmpty) seenIds.add(idKey);
      if (mediaKey.isNotEmpty) seenMedia.add(mediaKey);
      if (textKey.isNotEmpty) seenText.add(textKey);

      final bucketIndex = _classifyStoryTopic(s);
      if (buckets[bucketIndex].length < 12) {
        buckets[bucketIndex].add(s);
      }
    }

    return List.generate(_defaultTopics.length, (i) {
      final topic = _defaultTopics[i];
      final matched = buckets[i];
      return _TopicGroup(
        title: topic,
        items: matched.isNotEmpty
            ? matched
            : [
                StoryItem(
                  id: 'topic_$i',
                  title: topic,
                  description: 'Подборка «$topic» в Ноябрьске',
                ),
              ],
        fallbackAsset: AppIcons.storyFallbacks[i],
      );
    });
  }

  @override
  Widget build(BuildContext context) {
    final groups = _buildGroups(stories);
    final isDesktop = AppBreakpoints.isDesktop(context);
    final side = AppSpacing.side(context);
    final cardHeight = isDesktop ? 165.0 : 104.0;

    final listWidget = SizedBox(
      height: cardHeight,
      child: ListView.separated(
        padding: EdgeInsets.symmetric(horizontal: isDesktop ? 0 : side),
        scrollDirection: Axis.horizontal,
        itemCount: groups.length,
        separatorBuilder: (_, _) => SizedBox(width: isDesktop ? 16 : 8),
        itemBuilder: (context, index) {
          final group = groups[index];
          final cover = group.items.first;
          final width = isDesktop
              ? (index == 0 ? 212.0 : 186.0)
              : (index == 0 ? 124.0 : 104.0);
          final useBakedAsset = group.fallbackAsset != null;

          return InteractiveScale(
            onTap: () => Navigator.of(context, rootNavigator: true).push(
              PageRouteBuilder(
                opaque: false,
                transitionDuration: const Duration(milliseconds: 260),
                reverseTransitionDuration: const Duration(milliseconds: 200),
                pageBuilder: (_, _, _) => _StoryViewer(
                  topicTitle: group.title,
                  stories: group.items,
                  fallbackAsset: group.fallbackAsset,
                ),
                transitionsBuilder: (_, animation, _, child) {
                  final curved = CurvedAnimation(
                    parent: animation,
                    curve: Curves.easeOutCubic,
                  );
                  return FadeTransition(
                    opacity: curved,
                    child: ScaleTransition(
                      scale: Tween<double>(begin: 0.94, end: 1.0).animate(curved),
                      child: child,
                    ),
                  );
                },
              ),
            ),
            child: ClipRRect(
              borderRadius: BorderRadius.circular(16),
              child: SizedBox(
                width: width,
                height: cardHeight,
                child: useBakedAsset
                    ? Image.asset(
                        group.fallbackAsset!,
                        fit: BoxFit.cover,
                        filterQuality: FilterQuality.high,
                      )
                    : Stack(
                        fit: StackFit.expand,
                        children: [
                          if (cover.previewUrl != null &&
                              cover.previewUrl!.isNotEmpty)
                            CachedNetworkImage(
                              imageUrl: cover.previewUrl!,
                              fit: BoxFit.cover,
                              filterQuality: FilterQuality.high,
                              errorWidget: (_, _, _) => Image.asset(
                                AppIcons.storyFallbacks[
                                    index % AppIcons.storyFallbacks.length],
                                fit: BoxFit.cover,
                                filterQuality: FilterQuality.high,
                              ),
                            )
                          else
                            Image.asset(
                              AppIcons.storyFallbacks[
                                  index % AppIcons.storyFallbacks.length],
                              fit: BoxFit.cover,
                              filterQuality: FilterQuality.high,
                            ),
                          DecoratedBox(
                            decoration: BoxDecoration(
                              gradient: RadialGradient(
                                center: const Alignment(-0.2, -1.1),
                                radius: 1.25,
                                colors: [
                                  AppColors.accentCyan.withValues(alpha: 0.55),
                                  const Color(0xFF4459C4).withValues(alpha: 0.32),
                                  Colors.transparent,
                                ],
                                stops: const [0.0, 0.55, 1.0],
                              ),
                            ),
                          ),
                          DecoratedBox(
                            decoration: BoxDecoration(
                              borderRadius: BorderRadius.circular(16),
                              border: Border.all(
                                color: Colors.white.withValues(alpha: 0.85),
                                width: 1.2,
                              ),
                            ),
                          ),
                          Positioned(
                            left: 12,
                            top: 12,
                            right: 8,
                            child: Text(
                              group.title,
                              maxLines: 2,
                              overflow: TextOverflow.ellipsis,
                              style: const TextStyle(
                                fontFamily: AppTypography.fontFamily,
                                color: Colors.white,
                                fontSize: 10,
                                fontWeight: FontWeight.w600,
                                height: 13.6 / 10,
                              ),
                            ),
                          ),
                        ],
                      ),
              ),
            ),
          );
        },
      ),
    );
    return isDesktop ? ResponsiveContainer(child: listWidget) : listWidget;
  }
}

class _StoryViewer extends StatefulWidget {
  final String topicTitle;
  final List<StoryItem> stories;
  final String? fallbackAsset;

  const _StoryViewer({
    required this.topicTitle,
    required this.stories,
    this.fallbackAsset,
  });

  @override
  State<_StoryViewer> createState() => _StoryViewerState();
}

class _StoryViewerState extends State<_StoryViewer> {
  int _index = 0;
  bool _isExpanded = false;
  VideoPlayerController? _videoController;

  @override
  void initState() {
    super.initState();
    _initMedia();
  }

  Future<void> _initMedia() async {
    final prev = _videoController;
    _videoController = null;
    await prev?.dispose();
    if (!mounted) return;
    final requestedIndex = _index;
    final story = widget.stories[requestedIndex];
    final mediaUri = story.isVideo ? AppFormatters.tryParseHttpUri(story.mediaUrl) : null;
    if (mediaUri != null) {
      final ctrl = VideoPlayerController.networkUrl(mediaUri);
      _videoController = ctrl;
      try {
        await ctrl.initialize();
        if (!mounted || _index != requestedIndex || _videoController != ctrl) {
          await ctrl.dispose();
          return;
        }
        await ctrl.setLooping(false);
        await ctrl.play();
        if (mounted && _index == requestedIndex && _videoController == ctrl) {
          setState(() {});
        }
      } catch (_) {
        if (_videoController == ctrl) {
          _videoController = null;
        }
        await ctrl.dispose();
      }
    }
  }

  void _step(int delta) {
    final next = _index + delta;
    if (next < 0 || next >= widget.stories.length) return;
    setState(() {
      _index = next;
      _isExpanded = false;
    });
    _initMedia();
  }

  @override
  void dispose() {
    _videoController?.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final story = widget.stories[_index];
    final fullText =
        (story.description != null && story.description!.trim().isNotEmpty)
            ? story.description!.trim()
            : story.title;
    final hasLongText = fullText.length > 75 || fullText.contains('\n');
    final imageUrl = story.mediaUrl ?? story.previewUrl;

    final hasPhotoOrVideo = (story.isVideo &&
            _videoController != null &&
            _videoController!.value.isInitialized) ||
        (imageUrl != null && imageUrl.isNotEmpty);

    return Scaffold(
      backgroundColor: hasPhotoOrVideo ? Colors.black : AppColors.bgDark,
      body: Stack(
        fit: StackFit.expand,
        children: [
          if (!hasPhotoOrVideo)
            AuroraBackground(
              child: Center(
                child: Padding(
                  padding: const EdgeInsets.symmetric(horizontal: 28),
                  child: Container(
                    width: double.infinity,
                    padding: const EdgeInsets.all(24),
                    decoration: BoxDecoration(
                      color: AppColors.surfaceIce.withValues(alpha: 0.16),
                      borderRadius: BorderRadius.circular(24),
                      border: Border.all(
                        color: Colors.white.withValues(alpha: 0.24),
                        width: 1,
                      ),
                    ),
                    child: Column(
                      mainAxisSize: MainAxisSize.min,
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Container(
                          padding: const EdgeInsets.symmetric(
                            horizontal: 10,
                            vertical: 4,
                          ),
                          decoration: BoxDecoration(
                            color: AppColors.badgeDark,
                            borderRadius: BorderRadius.circular(8),
                          ),
                          child: Text(
                            widget.topicTitle.toUpperCase(),
                            style: const TextStyle(
                              fontFamily: AppTypography.fontFamily,
                              color: AppColors.accentCyan,
                              fontSize: 10,
                              letterSpacing: 0.5,
                              fontWeight: FontWeight.w600,
                            ),
                          ),
                        ),
                        const SizedBox(height: 16),
                        Text(
                          story.title,
                          style: const TextStyle(
                            fontFamily: AppTypography.fontFamily,
                            color: Colors.white,
                            fontSize: 22,
                            height: 1.28,
                            fontWeight: FontWeight.w700,
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
              ),
            ),
          SafeArea(
            child: Stack(
              fit: StackFit.expand,
              children: [
                if (hasPhotoOrVideo)
                  Center(
                    child: story.isVideo &&
                            _videoController != null &&
                            _videoController!.value.isInitialized
                        ? AspectRatio(
                            aspectRatio: _videoController!.value.aspectRatio,
                            child: VideoPlayer(_videoController!),
                          )
                        : CachedNetworkImage(
                            imageUrl: imageUrl!,
                            fit: BoxFit.contain,
                            width: double.infinity,
                            height: double.infinity,
                            errorWidget: (_, _, _) => const Icon(
                              Icons.broken_image,
                              color: Colors.white54,
                              size: 48,
                            ),
                          ),
                  ),
            if (!_isExpanded)
              Row(
                children: [
                  Expanded(
                    child: GestureDetector(
                      behavior: HitTestBehavior.translucent,
                      onTap: () => _step(-1),
                    ),
                  ),
                  Expanded(
                    child: GestureDetector(
                      behavior: HitTestBehavior.translucent,
                      onTap: () => _step(1),
                    ),
                  ),
                ],
              ),
            Positioned(
              top: 10,
              left: 12,
              right: 12,
              child: Column(
                children: [
                  Row(
                    children: List.generate(
                      widget.stories.length,
                      (i) => Expanded(
                        child: Container(
                          height: 3,
                          margin: const EdgeInsets.symmetric(horizontal: 2),
                          decoration: BoxDecoration(
                            color: i == _index ? Colors.white : Colors.white38,
                            borderRadius: BorderRadius.circular(2),
                          ),
                        ),
                      ),
                    ),
                  ),
                  const SizedBox(height: 10),
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Container(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 12,
                          vertical: 5,
                        ),
                        decoration: BoxDecoration(
                          color: Colors.black45,
                          borderRadius: BorderRadius.circular(14),
                        ),
                        child: Text(
                          widget.topicTitle,
                          style: const TextStyle(
                            fontFamily: AppTypography.fontFamily,
                            color: Colors.white,
                            fontSize: 13,
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                      ),
                      Container(
                        decoration: const BoxDecoration(
                          color: Colors.black45,
                          shape: BoxShape.circle,
                        ),
                        child: IconButton(
                          icon: const AppSvgIcon(
                            AppIcons.close,
                            size: 20,
                            color: Colors.white,
                          ),
                          onPressed: () => Navigator.pop(context),
                        ),
                      ),
                    ],
                  ),
                ],
              ),
            ),
            Positioned(
              left: 0,
              right: 0,
              bottom: 0,
              child: AnimatedContainer(
                duration: const Duration(milliseconds: 260),
                curve: Curves.easeOutCubic,
                padding: EdgeInsets.fromLTRB(16, _isExpanded ? 56 : 36, 16, 18),
                decoration: BoxDecoration(
                  gradient: LinearGradient(
                    begin: Alignment.topCenter,
                    end: Alignment.bottomCenter,
                    colors: [
                      Colors.transparent,
                      Colors.black.withValues(alpha: _isExpanded ? 0.88 : 0.78),
                    ],
                  ),
                ),
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    if (_isExpanded)
                      ConstrainedBox(
                        constraints: BoxConstraints(
                          maxHeight: MediaQuery.sizeOf(context).height * 0.55,
                        ),
                        child: SingleChildScrollView(
                          child: Text(
                            fullText,
                            style: const TextStyle(
                              fontFamily: AppTypography.fontFamily,
                              color: Colors.white,
                              fontSize: 15,
                              height: 1.45,
                            ),
                          ),
                        ),
                      )
                    else
                      Text(
                        fullText,
                        maxLines: 2,
                        overflow: TextOverflow.ellipsis,
                        style: const TextStyle(
                          fontFamily: AppTypography.fontFamily,
                          color: Colors.white,
                          fontSize: 15,
                          height: 1.35,
                          fontWeight: FontWeight.w500,
                        ),
                      ),
                    const SizedBox(height: 8),
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        if (hasLongText)
                          GestureDetector(
                            onTap: () => setState(() => _isExpanded = !_isExpanded),
                            child: Text(
                              _isExpanded ? 'Свернуть' : 'Ещё',
                              style: const TextStyle(
                                color: Colors.white,
                                fontSize: 14,
                                fontWeight: FontWeight.w700,
                                decoration: TextDecoration.underline,
                                decorationColor: Colors.white,
                              ),
                            ),
                          )
                        else
                          const SizedBox.shrink(),
                        Text(
                          '${_index + 1} / ${widget.stories.length}',
                          style: const TextStyle(color: Colors.white70, fontSize: 12),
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
        ],
      ),
    );
  }
}
