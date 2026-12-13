import 'dart:ui';
import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter_svg/flutter_svg.dart';
import 'package:go_router/go_router.dart';
import 'package:url_launcher/url_launcher.dart';
import '../theme/app_theme.dart';
import '../utils/scroll_bus.dart';

class YaLogoBadge extends StatelessWidget {
  final double size;
  const YaLogoBadge({super.key, this.size = 40});

  @override
  Widget build(BuildContext context) {
    return ClipRRect(
      borderRadius: BorderRadius.circular(size * 0.24),
      child: Container(
        width: size,
        height: size,
        color: Colors.white.withValues(alpha: 0.16),
        child: Image.asset(
          AppIcons.logoYaPng,
          width: size,
          height: size,
          fit: BoxFit.cover,
          filterQuality: FilterQuality.high,
        ),
      ),
    );
  }
}

class MainShell extends StatelessWidget {
  final StatefulNavigationShell navigationShell;

  const MainShell({super.key, required this.navigationShell});

  void _onTabTap(int index) {
    if (index == navigationShell.currentIndex) {
      navigationShell.goBranch(index, initialLocation: true);
      ScrollBus.scrollTabToTop(index);
    } else {
      navigationShell.goBranch(index);
    }
  }

  @override
  Widget build(BuildContext context) {
    final isDesktop = AppBreakpoints.isDesktop(context);
    return AuroraBackground(
      child: Scaffold(
        backgroundColor: Colors.transparent,
        extendBody: true,
        appBar: PreferredSize(
          preferredSize: Size.fromHeight(isDesktop ? 80 : 64),
          child: AppHeaderBar(
            currentIndex: navigationShell.currentIndex,
            onSelectTab: _onTabTap,
          ),
        ),
        endDrawer: isDesktop
            ? null
            : AppDrawer(
                currentIndex: navigationShell.currentIndex,
                onSelectTab: (index) {
                  Navigator.pop(context);
                  _onTabTap(index);
                },
                onSelectAfisha: () {
                  Navigator.pop(context);
                  navigationShell.goBranch(0, initialLocation: true);
                  Future.delayed(
                    const Duration(milliseconds: 120),
                    ScrollBus.scrollToAfisha,
                  );
                },
              ),
        body: navigationShell,
        bottomNavigationBar: isDesktop
            ? null
            : AppBottomNav(
                currentIndex: navigationShell.currentIndex,
                onTap: _onTabTap,
              ),
      ),
    );
  }
}

class AppHeaderBar extends StatelessWidget {
  final int? currentIndex;
  final ValueChanged<int> onSelectTab;

  const AppHeaderBar({
    super.key,
    required this.currentIndex,
    required this.onSelectTab,
  });

  @override
  Widget build(BuildContext context) {
    final isDesktop = AppBreakpoints.isDesktop(context);
    return SafeArea(
      bottom: false,
      child: ResponsiveContainer(
        child: SizedBox(
          height: isDesktop ? 80 : 64,
          child: Row(
            children: [
              InteractiveScale(
                onTap: () => onSelectTab(0),
                child: const Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    YaLogoBadge(size: 40),
                    SizedBox(width: 28),
                    Text(
                      'Ноябрьск',
                      style: TextStyle(
                        fontFamily: AppTypography.fontFamily,
                        color: Colors.white,
                        fontWeight: FontWeight.w700,
                        fontSize: 14,
                        height: 19.1 / 14,
                      ),
                    ),
                  ],
                ),
              ),
              const Spacer(),
              if (isDesktop) ...[
                _DesktopHeaderLink(
                  label: 'Афиша',
                  selected: currentIndex == 0,
                  onTap: () => onSelectTab(0),
                ),
                const SizedBox(width: 24),
                _DesktopHeaderLink(
                  label: 'Новости',
                  selected: currentIndex == 1,
                  onTap: () => onSelectTab(1),
                ),
                const SizedBox(width: 24),
                _DesktopHeaderLink(
                  label: 'Контакты',
                  selected: false,
                  onTap: () => context.push('/page/contacts'),
                ),
                if (kIsWeb) ...[
                  const SizedBox(width: 16),
                  const _DownloadAppButton(compact: true),
                ],
                const SizedBox(width: 16),
                PrimaryGradientButton(
                  label: 'Предложить мероприятие',
                  iconAsset: AppIcons.add,
                  height: 44,
                  expand: false,
                  padding: const EdgeInsets.symmetric(horizontal: 18),
                  onTap: () => onSelectTab(2),
                ),
              ] else
                Builder(
                  builder: (ctx) => InteractiveScale(
                    onTap: () => Scaffold.of(ctx).openEndDrawer(),
                    child: const Padding(
                      padding: EdgeInsets.symmetric(vertical: 8),
                      child: AppSvgIcon(
                        AppIcons.burger,
                        size: 24,
                        color: Colors.white,
                      ),
                    ),
                  ),
                ),
            ],
          ),
        ),
      ),
    );
  }
}

class _DesktopHeaderLink extends StatelessWidget {
  final String label;
  final bool selected;
  final VoidCallback onTap;

  const _DesktopHeaderLink({
    required this.label,
    required this.selected,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    return InteractiveScale(
      onTap: onTap,
      child: Text(
        label,
        style: TextStyle(
          fontFamily: AppTypography.fontFamily,
          color: selected ? AppColors.accentCyan : Colors.white,
          fontSize: 14,
          fontWeight: selected ? FontWeight.w700 : FontWeight.w400,
        ),
      ),
    );
  }
}

class AppBottomNav extends StatelessWidget {
  final int? currentIndex;
  final ValueChanged<int> onTap;

  const AppBottomNav({super.key, required this.currentIndex, required this.onTap});

  @override
  Widget build(BuildContext context) {
    final bottomPadding = MediaQuery.paddingOf(context).bottom;
    return Padding(
      padding: EdgeInsets.fromLTRB(
        8,
        0,
        8,
        bottomPadding > 0 ? bottomPadding : 10,
      ),
      child: ClipRRect(
        borderRadius: BorderRadius.circular(AppSpacing.radiusMd),
        child: BackdropFilter(
          filter: ImageFilter.blur(sigmaX: 13, sigmaY: 13),
          child: Container(
            height: 68,
            padding: const EdgeInsets.symmetric(horizontal: 5, vertical: 4),
            decoration: BoxDecoration(
              color: const Color(0xFF181E53).withValues(alpha: 0.14),
              borderRadius: BorderRadius.circular(AppSpacing.radiusMd),
              border: Border.all(
                color: Colors.white.withValues(alpha: 0.24),
                width: 1,
              ),
            ),
            child: Row(
              children: [
                _NavTabItem(
                  iconAsset: AppIcons.home,
                  label: 'Главная',
                  selected: currentIndex == 0,
                  onTap: () => onTap(0),
                ),
                const SizedBox(width: 20),
                _NavTabItem(
                  iconAsset: AppIcons.news,
                  label: 'Новости',
                  selected: currentIndex == 1,
                  onTap: () => onTap(1),
                ),
                const SizedBox(width: 20),
                _NavTabItem(
                  iconAsset: AppIcons.add,
                  label: 'Предложить',
                  selected: currentIndex == 2,
                  onTap: () => onTap(2),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _NavTabItem extends StatelessWidget {
  final String iconAsset;
  final String label;
  final bool selected;
  final VoidCallback onTap;

  const _NavTabItem({
    required this.iconAsset,
    required this.label,
    required this.selected,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    return Expanded(
      child: GestureDetector(
        onTap: onTap,
        behavior: HitTestBehavior.opaque,
        child: SizedBox(
          height: 56,
          child: ClipRRect(
            borderRadius: BorderRadius.circular(AppSpacing.radiusMd),
            child: AnimatedContainer(
              duration: const Duration(milliseconds: 220),
              curve: Curves.easeOutCubic,
              decoration: BoxDecoration(
                borderRadius: BorderRadius.circular(AppSpacing.radiusMd),
                color: selected ? AppColors.mobileNavActive : Colors.transparent,
              ),
              child: Stack(
                fit: StackFit.expand,
                children: [
                  AnimatedOpacity(
                    opacity: selected ? 1.0 : 0.0,
                    duration: const Duration(milliseconds: 220),
                    curve: Curves.easeOutCubic,
                    child: Align(
                      alignment: Alignment.bottomCenter,
                      child: Transform.translate(
                        offset: const Offset(0, 27),
                        child: ImageFiltered(
                          imageFilter: ImageFilter.blur(sigmaX: 11, sigmaY: 11),
                          child: Container(
                            width: 73,
                            height: 34,
                            decoration: BoxDecoration(
                              color: AppColors.accentCyan.withValues(alpha: 0.62),
                              borderRadius: const BorderRadius.all(
                                Radius.elliptical(73, 34),
                              ),
                            ),
                          ),
                        ),
                      ),
                    ),
                  ),
                  Column(
                    mainAxisAlignment: MainAxisAlignment.center,
                    children: [
                      AppSvgIcon(
                        iconAsset,
                        size: 24,
                        color: Colors.white,
                      ),
                      const SizedBox(height: 4),
                      Text(
                        label,
                        style: AppTypography.navLabel,
                      ),
                    ],
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class AppDrawer extends StatelessWidget {
  final int? currentIndex;
  final ValueChanged<int> onSelectTab;
  final VoidCallback onSelectAfisha;

  const AppDrawer({
    super.key,
    this.currentIndex,
    required this.onSelectTab,
    required this.onSelectAfisha,
  });

  @override
  Widget build(BuildContext context) {
    final screenWidth = MediaQuery.sizeOf(context).width;
    return Drawer(
      width: screenWidth,
      backgroundColor: Colors.transparent,
      elevation: 0,
      child: AuroraBackground(
        child: BackdropFilter(
          filter: ImageFilter.blur(sigmaX: 50, sigmaY: 50),
          child: Container(
            color: AppColors.drawerOverlay,
            child: SafeArea(
              child: Column(
                children: [
                  Padding(
                    padding: const EdgeInsets.fromLTRB(22, 12, 14, 12),
                    child: Row(
                      children: [
                        const YaLogoBadge(size: 40),
                        const SizedBox(width: 28),
                        const Text(
                          'Ноябрьск',
                          style: TextStyle(
                            fontFamily: AppTypography.fontFamily,
                            color: Colors.white,
                            fontSize: 14,
                            fontWeight: FontWeight.w700,
                          ),
                        ),
                        const Spacer(),
                        IconButton(
                          icon: const AppSvgIcon(
                            AppIcons.close,
                            size: 24,
                            color: Colors.white,
                          ),
                          onPressed: () => Navigator.pop(context),
                        ),
                        if (kIsWeb) ...[
                          const SizedBox(height: 16),
                          const _DownloadAppButton(compact: false),
                        ],
                      ],
                    ),
                  ),
                  Expanded(
                    child: ListView(
                      padding: const EdgeInsets.fromLTRB(22, 16, 22, 20),
                      children: [
                        _menuCapsuleItem(
                          title: 'Афиша мероприятий',
                          selected: currentIndex == 0,
                          onTap: onSelectAfisha,
                        ),
                        const SizedBox(height: 8),
                        _menuCapsuleItem(
                          title: 'Новости',
                          selected: currentIndex == 1,
                          onTap: () => onSelectTab(1),
                        ),
                        const SizedBox(height: 8),
                        _menuCapsuleItem(
                          title: 'Предложить мероприятие',
                          selected: currentIndex == 2,
                          onTap: () => onSelectTab(2),
                        ),
                        const SizedBox(height: 28),
                        Text(
                          'ИНФОРМАЦИЯ',
                          style: AppTypography.sectionCaption.copyWith(
                            color: Colors.white.withValues(alpha: 0.50),
                          ),
                        ),
                        const SizedBox(height: 12),
                        _infoLink(context, 'Политика конфиденциальности', 'privacy'),
                        _infoLink(context, 'Обработка персональных данных', 'personal-data'),
                        _infoLink(context, 'Условия использования', 'terms'),
                        _infoLink(context, 'Контакты', 'contacts'),
                        const SizedBox(height: 26),
                        Text(
                          'КОНТАКТЫ',
                          style: AppTypography.sectionCaption.copyWith(
                            color: Colors.white.withValues(alpha: 0.50),
                          ),
                        ),
                        const SizedBox(height: 12),
                        GestureDetector(
                          onTap: () => launchUrl(Uri.parse('tel:+78000000000')),
                          child: const Text(
                            '+7 800 000 00 00',
                            style: AppTypography.menuLink,
                          ),
                        ),
                        const SizedBox(height: 14),
                        Align(
                          alignment: Alignment.centerLeft,
                          child: InteractiveScale(
                            onTap: () => launchUrl(
                              Uri.parse('https://max.ru'),
                              mode: LaunchMode.externalApplication,
                            ),
                            child: Image.asset(
                              AppIcons.logoMaxWhitePng,
                              height: 20,
                              fit: BoxFit.contain,
                            ),
                          ),
                        ),
                        if (kIsWeb) ...[
                          const SizedBox(height: 16),
                          const _DownloadAppButton(compact: false),
                        ],
                      ],
                    ),
                  ),
                  const Divider(height: 1, color: AppColors.dividerSlate),
                  Padding(
                    padding: const EdgeInsets.fromLTRB(22, 18, 22, 18),
                    child: Row(
                      children: [
                        SvgPicture.asset(
                          AppIcons.logoMy,
                          width: 45,
                          height: 30,
                          colorFilter: const ColorFilter.mode(
                            Colors.white,
                            BlendMode.srcIn,
                          ),
                        ),
                        const SizedBox(width: 14),
                        const Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              'MyMerro',
                              style: TextStyle(
                                fontFamily: AppTypography.fontFamily,
                                color: Colors.white,
                                fontSize: 14,
                                fontWeight: FontWeight.w700,
                                height: 22 / 14,
                              ),
                            ),
                            Text(
                              'Городские события и возможности',
                              style: TextStyle(
                                fontFamily: AppTypography.fontFamily,
                                color: Colors.white,
                                fontSize: 11,
                                fontWeight: FontWeight.w400,
                                height: 18 / 11,
                              ),
                            ),
                          ],
                        ),
                        if (kIsWeb) ...[
                          const SizedBox(height: 16),
                          const _DownloadAppButton(compact: false),
                        ],
                      ],
                    ),
                  ),
                  const Divider(height: 1, color: AppColors.dividerSlate),
                  const Padding(
                    padding: EdgeInsets.fromLTRB(22, 14, 22, 16),
                    child: Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Text('2026, Я – Город', style: AppTypography.menuLink),
                        Text('Ноябрьск', style: AppTypography.menuLink),
                        if (kIsWeb) ...[
                          const SizedBox(height: 16),
                          const _DownloadAppButton(compact: false),
                        ],
                      ],
                    ),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }

  Widget _menuCapsuleItem({
    required String title,
    required bool selected,
    required VoidCallback onTap,
  }) {
    return InteractiveScale(
      onTap: onTap,
      child: ClipRRect(
        borderRadius: BorderRadius.circular(AppSpacing.radiusMd),
        child: Container(
          height: 53,
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(AppSpacing.radiusMd),
            color: selected
                ? Colors.white.withValues(alpha: 0.10)
                : Colors.white.withValues(alpha: 0.01),
            border: Border.all(
              color: selected
                  ? Colors.white.withValues(alpha: 0.65)
                  : Colors.white.withValues(alpha: 0.24),
              width: 1,
            ),
          ),
          child: Stack(
            fit: StackFit.expand,
            children: [
              if (selected)
                Positioned(
                  left: 68,
                  right: 68,
                  bottom: -18,
                  height: 20,
                  child: ImageFiltered(
                    imageFilter: ImageFilter.blur(sigmaX: 14, sigmaY: 11),
                    child: DecoratedBox(
                      decoration: BoxDecoration(
                        color: AppColors.accentCyan.withValues(alpha: 0.45),
                        borderRadius: const BorderRadius.all(
                          Radius.elliptical(180, 20),
                        ),
                      ),
                    ),
                  ),
                ),
              Padding(
                padding: const EdgeInsets.fromLTRB(16, 0, 8, 0),
                child: Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Text(title, style: AppTypography.menuLink),
                    if (!selected) const FigmaMenuArrowBox(bordered: true),
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _infoLink(BuildContext context, String title, String slug) {
    return InkWell(
      onTap: () {
        Navigator.pop(context);
        context.push('/page/$slug');
      },
      child: Padding(
        padding: const EdgeInsets.symmetric(vertical: 10),
        child: Row(
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: [
            Expanded(child: Text(title, style: AppTypography.menuLink)),
            const FigmaMenuArrowBox(bordered: false),
          ],
        ),
      ),
    );
  }
}

class DesktopFooter extends StatelessWidget {
  const DesktopFooter({super.key});

  @override
  Widget build(BuildContext context) {
    if (!AppBreakpoints.isDesktop(context)) return const SizedBox.shrink();
    return Container(
      margin: const EdgeInsets.only(top: 48),
      decoration: BoxDecoration(
        color: const Color(0xFF141E36).withValues(alpha: 0.85),
        border: const Border(top: BorderSide(color: AppColors.dividerSlate, width: 1)),
      ),
      child: ResponsiveContainer(
        padding: const EdgeInsets.symmetric(horizontal: 32, vertical: 36),
        child: Column(
          children: [
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'РАЗДЕЛЫ',
                        style: AppTypography.sectionCaption.copyWith(
                          color: Colors.white.withValues(alpha: 0.5),
                        ),
                      ),
                      const SizedBox(height: 14),
                      _footerLink('Новости', () => context.go('/news')),
                      _footerLink('Предложить мероприятие', () => context.go('/propose')),
                    ],
                  ),
                ),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'ИНФОРМАЦИЯ',
                        style: AppTypography.sectionCaption.copyWith(
                          color: Colors.white.withValues(alpha: 0.5),
                        ),
                      ),
                      const SizedBox(height: 14),
                      _footerLink(
                        'Политика конфиденциальности',
                        () => context.push('/page/privacy'),
                      ),
                      _footerLink(
                        'Персональные данные',
                        () => context.push('/page/personal-data'),
                      ),
                      _footerLink(
                        'Условия использования',
                        () => context.push('/page/terms'),
                      ),
                      _footerLink('Контакты', () => context.push('/page/contacts')),
                    ],
                  ),
                ),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'КОНТАКТЫ',
                        style: AppTypography.sectionCaption.copyWith(
                          color: Colors.white.withValues(alpha: 0.5),
                        ),
                      ),
                      const SizedBox(height: 14),
                      _footerLink(
                        '+7 800 000 0000',
                        () => launchUrl(Uri.parse('tel:+78000000000')),
                      ),
                      const SizedBox(height: 8),
                      InteractiveScale(
                        onTap: () => launchUrl(
                          Uri.parse('https://max.ru'),
                          mode: LaunchMode.externalApplication,
                        ),
                        child: Image.asset(AppIcons.logoMaxWhitePng, height: 20),
                      ),
                    ],
                  ),
                ),
                const SizedBox(width: 24),
                Column(
                  crossAxisAlignment: CrossAxisAlignment.end,
                  children: [
                    Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        SvgPicture.asset(
                          AppIcons.logoMy,
                          width: 45,
                          height: 30,
                          colorFilter: const ColorFilter.mode(
                            Colors.white,
                            BlendMode.srcIn,
                          ),
                        ),
                        const SizedBox(width: 12),
                        const Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              'MyMerro',
                              style: TextStyle(
                                color: Colors.white,
                                fontSize: 14,
                                fontWeight: FontWeight.w700,
                              ),
                            ),
                            Text(
                              'Городские события\nи возможности',
                              style: TextStyle(
                                color: Colors.white70,
                                fontSize: 11,
                                height: 1.3,
                              ),
                            ),
                          ],
                        ),
                      ],
                    ),
                    if (kIsWeb) ...[
                      const SizedBox(height: 16),
                      const _DownloadAppButton(compact: false),
                    ],
                  ],
                ),
              ],
            ),
            const SizedBox(height: 28),
            Divider(height: 1, color: AppColors.dividerSlate.withValues(alpha: 0.55)),
            const SizedBox(height: 18),
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Text(
                  '2026, Я – Город',
                  style: AppTypography.menuLink.copyWith(
                    color: Colors.white.withValues(alpha: 0.78),
                  ),
                ),
                Text(
                  'Ноябрьск',
                  style: AppTypography.menuLink.copyWith(
                    color: Colors.white.withValues(alpha: 0.78),
                  ),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }

  Widget _footerLink(String title, VoidCallback onTap) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 8),
      child: InteractiveScale(
        onTap: onTap,
        child: Text(
          title,
          style: AppTypography.menuLink.copyWith(
            color: Colors.white.withValues(alpha: 0.85),
          ),
        ),
      ),
    );
  }
}

class _DownloadAppButton extends StatelessWidget {
  final bool compact;
  const _DownloadAppButton({required this.compact});

  @override
  Widget build(BuildContext context) {
    return InteractiveScale(
      onTap: () => launchUrl(
        Uri.parse(AppIcons.apkDownloadUrl),
        mode: LaunchMode.externalApplication,
      ),
      child: Container(
        height: compact ? 44 : 52,
        padding: EdgeInsets.symmetric(horizontal: compact ? 14 : 16),
        decoration: BoxDecoration(
          color: Colors.white.withValues(alpha: 0.12),
          borderRadius: BorderRadius.circular(AppSpacing.radiusMd),
          border: Border.all(
            color: Colors.white.withValues(alpha: 0.30),
            width: 1,
          ),
        ),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            ClipRRect(
              borderRadius: BorderRadius.circular(8),
              child: Image.asset(
                AppIcons.downloadAppPng,
                width: compact ? 26 : 32,
                height: compact ? 26 : 32,
                fit: BoxFit.cover,
              ),
            ),
            const SizedBox(width: 10),
            Column(
              mainAxisAlignment: MainAxisAlignment.center,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'Скачать приложение',
                  style: TextStyle(
                    fontFamily: AppTypography.fontFamily,
                    color: Colors.white,
                    fontSize: compact ? 12 : 13,
                    fontWeight: FontWeight.w600,
                    height: 1.2,
                  ),
                ),
                Text(
                  'Android APK',
                  style: TextStyle(
                    fontFamily: AppTypography.fontFamily,
                    color: Colors.white.withValues(alpha: 0.72),
                    fontSize: 10,
                    height: 1.2,
                  ),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}
