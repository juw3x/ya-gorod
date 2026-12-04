import 'package:cached_network_image/cached_network_image.dart';
import 'package:flutter/material.dart';
import 'package:video_player/video_player.dart';
import '../../../core/theme/app_theme.dart';
import '../../../data/models/home_models.dart';

class _TopicGroup {
  final String title;
  final List<StoryItem> items;
  const _TopicGroup({required this.title, required this.items});
}

class StoriesSection extends StatelessWidget {
  final List<StoryItem> stories;
  const StoriesSection({super.key, required this.stories});

  List<_TopicGroup> _groupByTopic(List<StoryItem> list) {
    final map = <String, List<StoryItem>>{};
    for (final s in list) {
      final key = s.title.trim().isEmpty ? 'События' : s.title.trim();
      map.putIfAbsent(key, () => []).add(s);
    }
    return map.entries
        .map((e) => _TopicGroup(title: e.key, items: e.value))
        .toList();
  }

  @override
  Widget build(BuildContext context) {
    if (stories.isEmpty) return const SizedBox.shrink();
    final groups = _groupByTopic(stories);
    final side = AppSpacing.side(context);

    return SizedBox(
      height: 112,
      child: ListView.separated(
        padding: EdgeInsets.symmetric(horizontal: side),
        scrollDirection: Axis.horizontal,
        itemCount: groups.length,
        separatorBuilder: (_, _) => const SizedBox(width: 8),
        itemBuilder: (context, index) {
          final group = groups[index];
          final cover = group.items.first;
          return InteractiveScale(
            onTap: () => Navigator.of(context, rootNavigator: true).push(
              PageRouteBuilder(
                opaque: false,
                transitionDuration: const Duration(milliseconds: 260),
                reverseTransitionDuration: const Duration(milliseconds: 200),
                pageBuilder: (_, _, _) => _StoryViewer(
                  topicTitle: group.title,
                  stories: group.items,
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
            child: Container(
              width: 112,
              height: 112,
              decoration: BoxDecoration(
                borderRadius: BorderRadius.circular(20),
                border: Border.all(
                  color: Colors.white.withValues(alpha: 0.85),
                  width: 1.5,
                ),
                boxShadow: [
                  BoxShadow(
                    color: Colors.black.withValues(alpha: 0.18),
                    blurRadius: 10,
                    offset: const Offset(0, 4),
                  ),
                ],
              ),
              child: ClipRRect(
                borderRadius: BorderRadius.circular(18.5),
                child: Stack(
                  fit: StackFit.expand,
                  children: [
                    if (cover.previewUrl != null && cover.previewUrl!.isNotEmpty)
                      CachedNetworkImage(
                        imageUrl: cover.previewUrl!,
                        fit: BoxFit.cover,
                        errorWidget: (_, _, _) => _fallbackBg(index),
                      )
                    else
                      _fallbackBg(index),
                    DecoratedBox(
                      decoration: BoxDecoration(
                        gradient: LinearGradient(
                          begin: Alignment.topCenter,
                          end: Alignment.bottomCenter,
                          colors: [
                            const Color(0xFF0A4E78).withValues(alpha: 0.62),
                            Colors.transparent,
                            Colors.black.withValues(alpha: 0.25),
                          ],
                          stops: const [0.0, 0.55, 1.0],
                        ),
                      ),
                    ),
                    Padding(
                      padding: const EdgeInsets.fromLTRB(10, 10, 10, 8),
                      child: Text(
                        group.title,
                        maxLines: 2,
                        overflow: TextOverflow.ellipsis,
                        style: const TextStyle(
                          fontFamily: AppTypography.fontFamily,
                          color: Colors.white,
                          fontSize: 12,
                          fontWeight: FontWeight.w600,
                          height: 1.15,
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
  }

  Widget _fallbackBg(int index) {
    final palettes = [
      [const Color(0xFF1F6DA8), const Color(0xFF0D2D52)],
      [const Color(0xFF2D86C9), const Color(0xFF3E4EB8)],
      [const Color(0xFF5647C9), const Color(0xFF189CD8)],
      [const Color(0xFF1995B8), const Color(0xFF1F4E8C)],
    ];
    final colors = palettes[index % palettes.length];
    return DecoratedBox(
      decoration: BoxDecoration(
        gradient: LinearGradient(
          colors: colors,
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
        ),
      ),
    );
  }
}

class _StoryViewer extends StatefulWidget {
  final String topicTitle;
  final List<StoryItem> stories;

  const _StoryViewer({required this.topicTitle, required this.stories});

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
    await _videoController?.dispose();
    _videoController = null;
    final story = widget.stories[_index];
    if (story.isVideo && story.mediaUrl != null) {
      final ctrl = VideoPlayerController.networkUrl(Uri.parse(story.mediaUrl!));
      _videoController = ctrl;
      try {
        await ctrl.initialize();
        await ctrl.setLooping(false);
        await ctrl.play();
        if (mounted) setState(() {});
      } catch (_) {
        await ctrl.dispose();
        _videoController = null;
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
    final fullText = (story.description != null && story.description!.trim().isNotEmpty)
        ? story.description!.trim()
        : story.title;
    final hasLongText = fullText.length > 75 || fullText.contains('\n');

    return Scaffold(
      backgroundColor: Colors.black,
      body: SafeArea(
        child: Stack(
          fit: StackFit.expand,
          children: [
            Center(
              child: story.isVideo &&
                      _videoController != null &&
                      _videoController!.value.isInitialized
                  ? AspectRatio(
                      aspectRatio: _videoController!.value.aspectRatio,
                      child: VideoPlayer(_videoController!),
                    )
                  : (story.mediaUrl ?? story.previewUrl) != null
                      ? CachedNetworkImage(
                          imageUrl: (story.mediaUrl ?? story.previewUrl)!,
                          fit: BoxFit.contain,
                          width: double.infinity,
                          height: double.infinity,
                          errorWidget: (_, _, _) => const Icon(
                            Icons.broken_image,
                            color: Colors.white54,
                            size: 48,
                          ),
                        )
                      : const Icon(Icons.auto_awesome, color: Colors.white54, size: 48),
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
    );
  }
}
