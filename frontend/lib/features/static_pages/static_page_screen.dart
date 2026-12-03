import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:url_launcher/url_launcher.dart';
import '../../core/theme/app_theme.dart';
import '../../core/utils/scroll_bus.dart';
import '../../core/widgets/main_shell.dart';
import '../not_found/not_found_screen.dart';

class _PageBlock {
  final String? heading;
  final List<String>? paragraphs;
  final List<String>? bullets;
  final List<({String text, bool bold})>? cardLines;

  const _PageBlock({
    this.heading,
    this.paragraphs,
    this.bullets,
    this.cardLines,
  });
}

class StaticPageScreen extends StatelessWidget {
  final String slug;

  const StaticPageScreen({super.key, required this.slug});

  void _goTab(BuildContext context, int index) {
    if (index == 0) context.go('/home');
    if (index == 1) context.go('/news');
    if (index == 2) context.go('/propose');
  }

  @override
  Widget build(BuildContext context) {
    final page = _pages[slug];
    if (page == null) return const NotFoundScreen();
    final isDesktop = AppBreakpoints.isDesktop(context);

    return AuroraBackground(
      child: Scaffold(
        backgroundColor: Colors.transparent,
        extendBody: true,
        appBar: PreferredSize(
          preferredSize: Size.fromHeight(isDesktop ? 80 : 64),
          child: AppHeaderBar(
            currentIndex: null,
            onSelectTab: (index) => _goTab(context, index),
          ),
        ),
        endDrawer: isDesktop
            ? null
            : AppDrawer(
                onSelectTab: (index) {
                  Navigator.pop(context);
                  _goTab(context, index);
                },
                onSelectAfisha: () {
                  Navigator.pop(context);
                  context.go('/home');
                  Future.delayed(
                    const Duration(milliseconds: 120),
                    ScrollBus.scrollToAfisha,
                  );
                },
              ),
        body: ListView(
          padding: EdgeInsets.only(top: 8, bottom: isDesktop ? 0 : 112),
          children: [
            ResponsiveContainer(
              padding: isDesktop ? null : EdgeInsets.zero,
              child: Container(
                padding: EdgeInsets.fromLTRB(
                  isDesktop ? 48 : 22,
                  isDesktop ? 36 : 24,
                  isDesktop ? 48 : 22,
                  32,
                ),
                decoration: BoxDecoration(
                  color: AppColors.surfaceIce,
                  borderRadius: BorderRadius.circular(AppSpacing.radiusLg),
                ),
                child: slug == 'contacts'
                    ? _buildContactsBody(context, isDesktop)
                    : _buildTextPageBody(page, isDesktop),
              ),
            ),
            if (isDesktop) const DesktopFooter(),
          ],
        ),
        bottomNavigationBar: isDesktop
            ? null
            : AppBottomNav(
                currentIndex: null,
                onTap: (index) => _goTab(context, index),
              ),
      ),
    );
  }

  Widget _buildTextPageBody(
    ({String title, String lead, List<_PageBlock> blocks}) page,
    bool isDesktop,
  ) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          page.title,
          style: AppTypography.pageTitle(isDesktop).copyWith(
            color: AppColors.textDark,
          ),
        ),
        if (page.lead.isNotEmpty) ...[
          const SizedBox(height: 12),
          Text(
            page.lead,
            style: TextStyle(
              fontFamily: AppTypography.fontFamily,
              color: AppColors.textDark,
              fontSize: isDesktop ? 18 : 16,
              fontWeight: FontWeight.w600,
              height: 1.4,
            ),
          ),
        ],
        const SizedBox(height: 24),
        ...page.blocks.asMap().entries.map((entry) {
          final indexStr = (entry.key + 1).toString().padLeft(2, '0');
          final b = entry.value;
          return Padding(
            padding: const EdgeInsets.only(bottom: 24),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Container(
                  width: 28,
                  height: 28,
                  margin: const EdgeInsets.only(top: 1),
                  decoration: BoxDecoration(
                    shape: BoxShape.circle,
                    border: Border.all(
                      color: AppColors.textMuted.withValues(alpha: 0.45),
                      width: 1,
                    ),
                  ),
                  alignment: Alignment.center,
                  child: Text(
                    indexStr,
                    style: const TextStyle(
                      fontFamily: AppTypography.fontFamily,
                      color: AppColors.textMuted,
                      fontSize: 11,
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                ),
                SizedBox(width: isDesktop ? 24 : 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      if (b.heading != null) ...[
                        Text(
                          b.heading!,
                          style: TextStyle(
                            fontFamily: AppTypography.fontFamily,
                            color: AppColors.textDark,
                            fontSize: isDesktop ? 20 : 17,
                            fontWeight: FontWeight.w700,
                            height: 1.25,
                          ),
                        ),
                        const SizedBox(height: 8),
                      ],
                      if (b.paragraphs != null)
                        ...b.paragraphs!.asMap().entries.map(
                              (pEntry) => Padding(
                                padding: EdgeInsets.only(
                                  bottom: pEntry.key == b.paragraphs!.length - 1
                                      ? (b.bullets != null || b.cardLines != null
                                          ? 10
                                          : 0)
                                      : 10,
                                ),
                                child: Text(pEntry.value, style: AppTypography.body),
                              ),
                            ),
                      if (b.bullets != null)
                        ...b.bullets!.map(
                          (item) => Padding(
                            padding: const EdgeInsets.only(bottom: 8),
                            child: Row(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                const Text(
                                  '—  ',
                                  style: TextStyle(
                                    color: AppColors.textMuted,
                                    fontWeight: FontWeight.w700,
                                  ),
                                ),
                                Expanded(
                                  child: Text(item, style: AppTypography.body),
                                ),
                              ],
                            ),
                          ),
                        ),
                      if (b.cardLines != null)
                        Container(
                          width: double.infinity,
                          padding: const EdgeInsets.all(16),
                          decoration: BoxDecoration(
                            color: AppColors.cardWhite,
                            borderRadius: BorderRadius.circular(AppSpacing.radiusMd),
                          ),
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: b.cardLines!
                                .map(
                                  (line) => Padding(
                                    padding: const EdgeInsets.only(bottom: 4),
                                    child: Text(
                                      line.text,
                                      style: AppTypography.body.copyWith(
                                        fontWeight: line.bold
                                            ? FontWeight.w700
                                            : FontWeight.w400,
                                      ),
                                    ),
                                  ),
                                )
                                .toList(),
                          ),
                        ),
                    ],
                  ),
                ),
              ],
            ),
          );
        }),
      ],
    );
  }

  Widget _buildContactsBody(BuildContext context, bool isDesktop) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          'Контакты',
          style: AppTypography.pageTitle(isDesktop).copyWith(
            color: AppColors.textDark,
          ),
        ),
        const SizedBox(height: 10),
        const Text(
          'Свяжитесь с командой «Я-Город», если хотите рассказать о событии, уточнить информацию или предложить сотрудничество.',
          style: TextStyle(
            fontFamily: AppTypography.fontFamily,
            color: AppColors.textDark,
            fontSize: 16,
            fontWeight: FontWeight.w600,
            height: 1.4,
          ),
        ),
        const SizedBox(height: 24),
        const Text(
          'Редакция',
          style: TextStyle(
            color: AppColors.textDark,
            fontSize: 18,
            fontWeight: FontWeight.w700,
          ),
        ),
        const SizedBox(height: 8),
        const Text(
          'Принимаем городские новости, истории жителей и предложения для афиши. В сообщении укажите тему обращения и удобный способ обратной связи.',
          style: AppTypography.body,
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
                'КОНТАКТНАЯ ИНФОРМАЦИЯ',
                style: AppTypography.sectionCaption.copyWith(
                  color: AppColors.textMuted,
                ),
              ),
              const SizedBox(height: 10),
              GestureDetector(
                onTap: () => launchUrl(Uri.parse('tel:+78000000000')),
                child: const Text(
                  '+7 800 000 0000',
                  style: TextStyle(
                    color: AppColors.textDark,
                    fontSize: 16,
                    fontWeight: FontWeight.w700,
                  ),
                ),
              ),
              const SizedBox(height: 6),
              GestureDetector(
                onTap: () => launchUrl(Uri.parse('mailto:hello@example.com')),
                child: const Text(
                  'hello@example.com',
                  style: AppTypography.body,
                ),
              ),
            ],
          ),
        ),
        const SizedBox(height: 24),
        const Text(
          'Организаторам мероприятий',
          style: TextStyle(
            color: AppColors.textDark,
            fontSize: 18,
            fontWeight: FontWeight.w700,
          ),
        ),
        const SizedBox(height: 8),
        const Text(
          'Расскажите, что планируете провести: концерт, выставку, встречу или мастер-класс. Добавьте название, описание, дату, место и афишу — так редакции будет проще подготовить публикацию.',
          style: AppTypography.body,
        ),
        const SizedBox(height: 14),
        PrimaryGradientButton(
          label: 'Предложить мероприятие',
          iconAsset: AppIcons.add,
          expand: !isDesktop,
          onTap: () => context.go('/propose'),
        ),
        const SizedBox(height: 24),
        const Text(
          'Реклама и сотрудничество',
          style: TextStyle(
            color: AppColors.textDark,
            fontSize: 18,
            fontWeight: FontWeight.w700,
          ),
        ),
        const SizedBox(height: 8),
        const Text(
          'В этом разделе можно разместить информацию о рекламных форматах, партнёрских проектах и размещении материалов. Для обсуждения достаточно кратко описать задачу и предполагаемые сроки.',
          style: AppTypography.body,
        ),
        const SizedBox(height: 12),
        _maxButton('По вопросам рекламы'),
        const SizedBox(height: 24),
        const Text(
          'Нашли ошибку?',
          style: TextStyle(
            color: AppColors.textDark,
            fontSize: 18,
            fontWeight: FontWeight.w700,
          ),
        ),
        const SizedBox(height: 8),
        const Text(
          'Укажите название материала и фрагмент, который нужно проверить. Команда проекта рассмотрит сообщение и уточнит информацию.',
          style: AppTypography.body,
        ),
        const SizedBox(height: 12),
        _maxButton('Напишите нам'),
      ],
    );
  }

  Widget _maxButton(String label) {
    return InteractiveScale(
      onTap: () => launchUrl(
        Uri.parse('https://max.ru'),
        mode: LaunchMode.externalApplication,
      ),
      child: Container(
        height: 52,
        padding: const EdgeInsets.symmetric(horizontal: 16),
        decoration: BoxDecoration(
          color: AppColors.cardWhite,
          borderRadius: BorderRadius.circular(AppSpacing.radiusMd),
        ),
        child: Row(
          children: [
            Image.asset(AppIcons.logoMaxDarkPng, height: 20, fit: BoxFit.contain),
            const SizedBox(width: 14),
            Expanded(
              child: Text(
                label,
                style: AppTypography.body.copyWith(fontWeight: FontWeight.w600),
              ),
            ),
          ],
        ),
      ),
    );
  }

  static const Map<String, ({String title, String lead, List<_PageBlock> blocks})> _pages = {
    'privacy': (
      title: 'Политика конфиденциальности',
      lead: 'Этот пример показывает оформление длинной информационной страницы: основные положения, списки и несколько разделов.',
      blocks: [
        _PageBlock(
          heading: 'Общая информация',
          paragraphs: [
            'Сервис «Я-Город» помогает знакомиться с городской афишей и новостями. На этой странице описывается, как может быть представлена информация о конфиденциальности при использовании сервиса.',
            'Текст подготовлен для демонстрации интерфейса. Он не описывает фактически действующие процедуры и будет заменён утверждённым документом.',
          ],
        ),
        _PageBlock(
          heading: 'Какие сведения могут использоваться',
          paragraphs: [
            'В окончательной версии здесь будет указан перечень сведений, необходимых для работы отдельных функций сервиса.',
          ],
          bullets: [
            'Информация, которую пользователь указывает в формах.',
            'Контактные данные для обратной связи.',
            'Материалы и файлы, прикреплённые к обращению.',
            'Сведения о настройках и использовании сайта.',
          ],
        ),
        _PageBlock(
          heading: 'Для чего нужна информация',
          paragraphs: [
            'В этом разделе можно описать назначение каждой категории сведений: рассмотрение предложений, подготовку публикаций, ответы на вопросы и улучшение работы сервиса.',
            'Цели использования, состав данных и условия их хранения будут подробно перечислены в окончательной редакции документа.',
          ],
        ),
        _PageBlock(
          heading: 'Настройки и безопасность',
          paragraphs: [
            'Здесь будет размещена информация о доступных настройках конфиденциальности, порядке управления данными и мерах защиты. Отдельным пунктом можно описать использование файлов cookie.',
          ],
        ),
        _PageBlock(
          heading: 'Обратная связь',
          paragraphs: [
            'Вопросы по содержанию документа можно будет направить по контактам оператора. Реквизиты и способы обращения появятся здесь после согласования.',
          ],
        ),
      ],
    ),
    'personal-data': (
      title: 'Политика обработки персональных данных',
      lead: 'Пример структуры документа об обработке персональных данных для проверки оформления страницы.',
      blocks: [
        _PageBlock(
          heading: 'Общие положения',
          paragraphs: [
            'Этот текст используется только как наполнение прототипа. Сведения об операторе, основаниях обработки и действующих процедурах должны быть добавлены в утверждённую версию.',
            'На странице предусмотрены разделы с заголовками, развёрнутыми абзацами и перечнями, чтобы оценить удобство чтения на мобильном экране.',
          ],
        ),
        _PageBlock(
          heading: 'Структура сведений',
          paragraphs: [
            'В окончательном документе здесь будут перечислены сведения, которые пользователь может передать при предложении мероприятия или обращении к команде проекта.',
          ],
          bullets: [
            'Имя или наименование организатора.',
            'Номер телефона и другие контактные сведения.',
            'Информация о мероприятии и месте его проведения.',
            'Дополнительные материалы, приложенные к форме.',
          ],
        ),
        _PageBlock(
          heading: 'Цели и условия обработки',
          paragraphs: [
            'В этом разделе можно подробно описать рассмотрение обращений, уточнение информации и подготовку материалов к размещению. Для каждой цели будут определены необходимые сведения и условия работы с ними.',
          ],
        ),
        _PageBlock(
          heading: 'Хранение и доступ',
          paragraphs: [
            'Здесь будут указаны сроки хранения, порядок доступа и правила передачи сведений. Точные условия в демонстрационной версии не устанавливаются.',
          ],
        ),
        _PageBlock(
          heading: 'Обращение пользователей',
          paragraphs: [
            'В утверждённой редакции будет описано, как направить запрос об уточнении, изменении или удалении сведений. Здесь же можно указать состав обращения и способы подтверждения запроса.',
          ],
        ),
        _PageBlock(
          heading: 'Сведения об операторе',
          cardLines: [
            (text: 'Ягородов Яков Яковлевич', bold: false),
            (text: '+7 800 000 0000', bold: true),
            (text: 'hello@example.com', bold: false),
            (text: 'Ноябрьск, пр. Ленина, 100', bold: false),
          ],
        ),
        _PageBlock(
          heading: 'Изменения документа',
          paragraphs: [
            'Номер редакции, дата утверждения и информация об обновлениях будут размещены в этом разделе после согласования текста.',
          ],
        ),
      ],
    ),
    'terms': (
      title: 'Условия использования',
      lead: 'Пример текста об использовании городского сервиса «Я-Город».',
      blocks: [
        _PageBlock(
          heading: 'О сервисе',
          paragraphs: [
            '«Я-Город» объединяет городскую афишу, новости и предложения жителей. Пользователь может просматривать материалы, знакомиться с программой мероприятий и переходить на сайты организаторов.',
            'Приведённые условия служат для демонстрации страницы и не являются действующим соглашением.',
          ],
        ),
        _PageBlock(
          heading: 'Просмотр материалов',
          paragraphs: [
            'На странице мероприятия можно увидеть описание, фотографии, дату, время и место проведения. Условия участия и покупки билетов могут быть указаны на внешнем сайте организатора.',
          ],
        ),
        _PageBlock(
          heading: 'Предложить мероприятие',
          paragraphs: [
            'Для подготовки публикации предусмотрена форма. В ней можно указать основные сведения о событии и приложить файлы.',
          ],
          bullets: [
            'Заполните название и описание.',
            'Укажите организатора, дату и временной интервал.',
            'Добавьте адрес, стоимость и необходимые ссылки.',
            'Прикрепите афишу или фотографии.',
          ],
        ),
        _PageBlock(
          heading: 'Обновление информации',
          paragraphs: [
            'Некоторые кнопки могут открывать сайты площадок и продажи билетов. Условия работы внешних ресурсов определяются их владельцами и доступны на соответствующих страницах.',
          ],
        ),
        _PageBlock(
          heading: 'Обратная связь',
          paragraphs: [
            'Данные о времени, месте и стоимости мероприятий могут меняться. В полной версии сервиса здесь будет описан порядок обновления публикаций и взаимодействия с организаторами.',
          ],
        ),
      ],
    ),
    'contacts': (
      title: 'Контакты',
      lead: '',
      blocks: [],
    ),
  };
}
