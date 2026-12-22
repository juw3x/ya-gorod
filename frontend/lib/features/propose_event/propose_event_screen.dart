import 'package:file_picker/file_picker.dart';
import 'package:flutter/gestures.dart';
import 'package:flutter/material.dart';
import 'package:intl/intl.dart';
import 'package:url_launcher/url_launcher.dart';
import '../../core/theme/app_theme.dart';
import '../../core/utils/noyabrsk_time.dart';
import '../../core/utils/scroll_bus.dart';
import '../../core/widgets/main_shell.dart';
import '../../data/repositories/api_repository.dart';

enum _PaymentOption { paid, free, invitation }

class ProposeEventScreen extends StatefulWidget {
  const ProposeEventScreen({super.key});

  @override
  State<ProposeEventScreen> createState() => _ProposeEventScreenState();
}

class _ProposeEventScreenState extends State<ProposeEventScreen> {
  static const int _maxFiles = 10;
  static const int _maxFileSizeBytes = 20 * 1024 * 1024;
  static const Color _fieldBorderColor = Color(0xFFBFBFBF);
  static const Color _calloutBg = Color(0xFFC6D4E4);
  static const Color _calloutText = Color(0xFF6A6F95);
  static const Color _radioActiveBorder = Color(0xFF127FD9);
  static const Color _radioIdleBorder = Color(0xFF93AAC2);
  static const Color _attachCardBg = Color(0xFF93AAC2);

  final _scrollController = ScrollController();
  final _formKey = GlobalKey<FormState>();
  final _titleCtrl = TextEditingController();
  final _subtitleCtrl = TextEditingController();
  final _descCtrl = TextEditingController();
  final _organizerCtrl = TextEditingController();
  final _contactNameCtrl = TextEditingController();
  final _phoneCtrl = TextEditingController();
  final _priceCtrl = TextEditingController();
  final _addressCtrl = TextEditingController();
  final _venueUrlCtrl = TextEditingController();
  final _ticketUrlCtrl = TextEditingController();

  static const _categories = [
    'Концерт',
    'Спектакль',
    'Кинопоказ',
    'Выставка',
    'Экскурсия',
    'Мастер-класс',
    'Обучение',
    'Фестиваль',
    'Ярмарка',
    'Спорт',
    'Другое',
  ];
  static const _ages = ['0+', '6+', '12+', '16+', '18+'];

  String? _category;
  String? _age;
  DateTime? _eventDate;
  TimeOfDay? _startTime;
  TimeOfDay? _endTime;
  _PaymentOption _paymentOption = _PaymentOption.paid;
  bool _isSubmitting = false;
  String? _scheduleError;
  String? _fileError;
  final List<PlatformFile> _files = [];
  final Map<PlatformFile, int?> _fileSizes = {};

  @override
  void initState() {
    super.initState();
    ScrollBus.proposeTop.addListener(_onScrollToTop);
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

  String _fmtTime(TimeOfDay t) =>
      '${t.hour.toString().padLeft(2, '0')}:${t.minute.toString().padLeft(2, '0')}';

  int _toMinutes(TimeOfDay t) => t.hour * 60 + t.minute;

  InputDecoration _fieldDecoration(
    String hint, {
    EdgeInsetsGeometry contentPadding =
        const EdgeInsets.symmetric(horizontal: 15, vertical: 14),
    Widget? suffixIcon,
  }) =>
      InputDecoration(
        hintText: hint,
        hintStyle: const TextStyle(
          fontFamily: AppTypography.fontFamily,
          color: AppColors.textMuted,
          fontSize: 12,
          height: 20 / 12,
          fontWeight: FontWeight.w400,
        ),
        filled: true,
        fillColor: AppColors.cardWhite,
        isDense: true,
        contentPadding: contentPadding,
        suffixIcon: suffixIcon,
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(AppSpacing.radiusMd),
          borderSide: const BorderSide(color: _fieldBorderColor, width: 1),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(AppSpacing.radiusMd),
          borderSide: const BorderSide(color: _fieldBorderColor, width: 1),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(AppSpacing.radiusMd),
          borderSide: const BorderSide(color: _radioActiveBorder, width: 1.5),
        ),
        errorBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(AppSpacing.radiusMd),
          borderSide: const BorderSide(color: Colors.redAccent, width: 1),
        ),
        focusedErrorBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(AppSpacing.radiusMd),
          borderSide: const BorderSide(color: Colors.redAccent, width: 1.5),
        ),
      );

  Future<void> _pickDate() async {
    final today = NoyabrskTime.dateOnly(NoyabrskTime.now());
    final d = await showDatePicker(
      context: context,
      initialDate: _eventDate ?? today,
      firstDate: today,
      lastDate: today.add(const Duration(days: 730)),
    );
    if (d != null) {
      setState(() {
        _eventDate = d;
        _scheduleError = null;
      });
    }
  }

  Future<void> _pickTime({required bool isStart}) async {
    final initial = isStart
        ? (_startTime ?? const TimeOfDay(hour: 18, minute: 0))
        : (_endTime ?? const TimeOfDay(hour: 20, minute: 0));
    final t = await showTimePicker(context: context, initialTime: initial);
    if (t != null) {
      setState(() {
        if (isStart) {
          _startTime = t;
        } else {
          _endTime = t;
        }
        _scheduleError = null;
      });
    }
  }

  Future<void> _pickFiles() async {
    setState(() => _fileError = null);
    final picked = await FilePicker.pickFiles(
      type: FileType.custom,
      allowedExtensions: [
        'pdf',
        'docx',
        'doc',
        'xlsx',
        'xls',
        'jpeg',
        'jpg',
        'png',
        'zip',
        'rar',
        '7z',
      ],
    );
    if (picked.isEmpty) return;

    final errors = <String>[];
    for (final f in picked) {
      if (_files.length >= _maxFiles) {
        errors.add('Максимум $_maxFiles файлов в одной заявке.');
        break;
      }
      final bytes = await f.length();
      if (bytes != null && bytes > _maxFileSizeBytes) {
        errors.add('Файл "${f.name}" превышает лимит 20 МБ.');
        continue;
      }
      _files.add(f);
      _fileSizes[f] = bytes;
    }
    if (!mounted) return;
    setState(() => _fileError = errors.isEmpty ? null : errors.join('\n'));
  }

  bool _validateSchedule() {
    if (_eventDate == null) {
      setState(() => _scheduleError = 'Укажите дату проведения мероприятия');
      return false;
    }
    if (_endTime != null && _startTime == null) {
      setState(
        () => _scheduleError =
            'Если указано время окончания, укажите и время начала',
      );
      return false;
    }
    if (_startTime != null &&
        _endTime != null &&
        _toMinutes(_endTime!) <= _toMinutes(_startTime!)) {
      setState(
        () => _scheduleError = 'Время окончания должно быть позже времени начала',
      );
      return false;
    }
    setState(() => _scheduleError = null);
    return true;
  }

  String? _requiredValidator(String? v) =>
      (v == null || v.trim().isEmpty) ? 'Обязательное поле' : null;

  String? _optionalUrlValidator(String? v) {
    if (v == null || v.trim().isEmpty) return null;
    final uri = Uri.tryParse(v.trim());
    if (uri == null ||
        !(uri.scheme == 'http' || uri.scheme == 'https') ||
        uri.host.isEmpty) {
      return 'Укажите ссылку с http:// или https://';
    }
    return null;
  }

  Future<void> _submit() async {
    final formOk = _formKey.currentState!.validate();
    final scheduleOk = _validateSchedule();
    if (!formOk || !scheduleOk || _isSubmitting) return;

    final isFree = _paymentOption != _PaymentOption.paid;
    final dateIso = DateFormat('yyyy-MM-dd').format(_eventDate!);
    setState(() => _isSubmitting = true);
    try {
      await ApiRepository.submitProposal(
        payload: {
          'title': _titleCtrl.text.trim(),
          'subtitle': _subtitleCtrl.text.trim(),
          'organizer': _organizerCtrl.text.trim(),
          'category': _category,
          'ageRating': _age,
          'description': _descCtrl.text.trim(),
          'scheduleType': 'single',
          'date': dateIso,
          'startTime': _startTime != null ? _fmtTime(_startTime!) : null,
          'endTime': _endTime != null ? _fmtTime(_endTime!) : null,
          'sessions': [
            {
              'date': dateIso,
              if (_startTime != null) 'startTime': _fmtTime(_startTime!),
              if (_endTime != null) 'endTime': _fmtTime(_endTime!),
            },
          ],
          'address': _addressCtrl.text.trim(),
          'venueUrl': _venueUrlCtrl.text.trim(),
          'isFree': isFree,
          'paymentType': _paymentOption.name,
          'price': isFree ? 0 : int.tryParse(_priceCtrl.text.trim()),
          'contactName': _contactNameCtrl.text.trim(),
          'phone': _phoneCtrl.text.trim(),
          'ticketUrl': _ticketUrlCtrl.text.trim(),
        },
        files: _files,
      );
    } catch (_) {
      if (!mounted) return;
      setState(() => _isSubmitting = false);
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Ошибка отправки на сервер. Проверьте подключение.'),
        ),
      );
      return;
    }
    if (!mounted) return;

    ScaffoldMessenger.of(context).showSnackBar(
      const SnackBar(content: Text('Заявка успешно отправлена на модерацию!')),
    );
    _formKey.currentState!.reset();
    for (final c in [
      _titleCtrl,
      _subtitleCtrl,
      _organizerCtrl,
      _descCtrl,
      _addressCtrl,
      _venueUrlCtrl,
      _priceCtrl,
      _contactNameCtrl,
      _phoneCtrl,
      _ticketUrlCtrl,
    ]) {
      c.clear();
    }
    setState(() {
      _isSubmitting = false;
      _category = null;
      _age = null;
      _eventDate = null;
      _startTime = null;
      _endTime = null;
      _paymentOption = _PaymentOption.paid;
      _scheduleError = null;
      _fileError = null;
      _files.clear();
      _fileSizes.clear();
    });
  }

  @override
  void dispose() {
    ScrollBus.proposeTop.removeListener(_onScrollToTop);
    _scrollController.dispose();
    for (final c in [
      _titleCtrl,
      _subtitleCtrl,
      _organizerCtrl,
      _descCtrl,
      _addressCtrl,
      _venueUrlCtrl,
      _priceCtrl,
      _contactNameCtrl,
      _phoneCtrl,
      _ticketUrlCtrl,
    ]) {
      c.dispose();
    }
    super.dispose();
  }

  Widget _sectionHeading(String text) => Padding(
        padding: const EdgeInsets.only(bottom: 16),
        child: Text(
          text,
          style: const TextStyle(
            fontFamily: AppTypography.fontFamily,
            color: AppColors.textDark,
            fontSize: 16,
            height: 20 / 16,
            fontWeight: FontWeight.w700,
          ),
        ),
      );

  Widget _pickerField({
    required String placeholder,
    required String? value,
    required String iconAsset,
    required VoidCallback onTap,
  }) {
    final hasValue = value != null && value.isNotEmpty;
    return InteractiveScale(
      onTap: onTap,
      pressedScale: 0.99,
      hoverScale: 1.0,
      child: Container(
        height: 48,
        padding: const EdgeInsets.symmetric(horizontal: 15),
        decoration: BoxDecoration(
          color: AppColors.cardWhite,
          borderRadius: BorderRadius.circular(AppSpacing.radiusMd),
          border: Border.all(color: _fieldBorderColor, width: 1),
        ),
        child: Row(
          children: [
            Expanded(
              child: Text(
                hasValue ? value : placeholder,
                style: TextStyle(
                  fontFamily: AppTypography.fontFamily,
                  color: hasValue ? AppColors.textDark : AppColors.textMuted,
                  fontSize: 12,
                  height: 20 / 12,
                  fontWeight: FontWeight.w400,
                ),
              ),
            ),
            AppSvgIcon(iconAsset, size: 22, color: AppColors.textDark),
          ],
        ),
      ),
    );
  }

  Widget _paymentPill(_PaymentOption option, String label) {
    final selected = _paymentOption == option;
    return Expanded(
      child: InteractiveScale(
        onTap: () => setState(() {
          _paymentOption = option;
          if (option != _PaymentOption.paid) {
            _priceCtrl.clear();
          }
        }),
        child: AnimatedContainer(
          duration: const Duration(milliseconds: 180),
          curve: Curves.easeOutCubic,
          height: 48,
          decoration: BoxDecoration(
            color: selected
                ? AppColors.cardWhite.withValues(alpha: 0.65)
                : Colors.transparent,
            borderRadius: BorderRadius.circular(AppSpacing.radiusMd),
            border: Border.all(
              color: selected ? _radioActiveBorder : _radioIdleBorder,
              width: selected ? 3.5 : 2.5,
            ),
          ),
          alignment: Alignment.center,
          padding: const EdgeInsets.symmetric(horizontal: 4),
          child: Text(
            label,
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            textAlign: TextAlign.center,
            style: TextStyle(
              fontFamily: AppTypography.fontFamily,
              color: selected ? AppColors.textDark : AppColors.textMuted,
              fontSize: 12,
              height: 20 / 12,
              fontWeight: FontWeight.w400,
            ),
          ),
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final isDesktop = AppBreakpoints.isDesktop(context);
    final inputTextStyle = const TextStyle(
      fontFamily: AppTypography.fontFamily,
      color: AppColors.textDark,
      fontSize: 12,
      height: 20 / 12,
      fontWeight: FontWeight.w400,
    );

    return Form(
      key: _formKey,
      child: ListView(
        controller: _scrollController,
        padding: EdgeInsets.only(top: 12, bottom: isDesktop ? 0 : 112),
        children: [
          ResponsiveContainer(
            padding: isDesktop ? null : EdgeInsets.zero,
            child: Container(
              padding: EdgeInsets.fromLTRB(
                isDesktop ? 48 : 22,
                isDesktop ? 40 : 40,
                isDesktop ? 48 : 22,
                32,
              ),
              decoration: BoxDecoration(
                color: AppColors.surfaceIce,
                borderRadius: BorderRadius.circular(AppSpacing.radiusLg),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'Предложить мероприятие',
                    style: AppTypography.pageTitle(isDesktop).copyWith(
                      color: AppColors.textDark,
                    ),
                  ),
                  const SizedBox(height: 20),
                  const Text(
                    'Расскажите о ближайшем событии\nв Ноябрьске',
                    style: TextStyle(
                      fontFamily: AppTypography.fontFamily,
                      color: AppColors.textDark,
                      fontSize: 18,
                      height: 26 / 18,
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                  const SizedBox(height: 24),
                  Row(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Padding(
                        padding: EdgeInsets.only(top: 1),
                        child: AppSvgIcon(
                          AppIcons.warning,
                          size: 24,
                          color: AppColors.textDark,
                        ),
                      ),
                      const SizedBox(width: 8),
                      Expanded(
                        child: Text.rich(
                          TextSpan(
                            style: const TextStyle(
                              fontFamily: AppTypography.fontFamily,
                              color: AppColors.textDark,
                              fontSize: 11,
                              height: 18 / 11,
                              fontWeight: FontWeight.w400,
                            ),
                            children: [
                              const TextSpan(
                                text: 'Музейные и долгосрочные мероприятия',
                                style: TextStyle(
                                  fontWeight: FontWeight.w600,
                                  fontStyle: FontStyle.italic,
                                ),
                              ),
                              const TextSpan(
                                text: ' направляйте\nна электронную почту ',
                              ),
                              TextSpan(
                                text: 'igorod89@mail.ru',
                                style: const TextStyle(
                                  decoration: TextDecoration.underline,
                                  decorationColor: AppColors.textDark,
                                ),
                                recognizer: TapGestureRecognizer()
                                  ..onTap = () => launchUrl(
                                        Uri.parse('mailto:igorod89@mail.ru'),
                                      ),
                              ),
                            ],
                          ),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 16),
                  Container(
                    width: double.infinity,
                    padding: const EdgeInsets.all(16),
                    decoration: BoxDecoration(
                      color: _calloutBg,
                      borderRadius: BorderRadius.circular(AppSpacing.radiusMd),
                    ),
                    child: const Text.rich(
                      TextSpan(
                        style: TextStyle(
                          fontFamily: AppTypography.fontFamily,
                          color: _calloutText,
                          fontSize: 11,
                          height: 18 / 11,
                          fontWeight: FontWeight.w400,
                        ),
                        children: [
                          TextSpan(
                            text: 'Долгосрочное мероприятие ',
                            style: TextStyle(
                              fontWeight: FontWeight.w600,
                              fontStyle: FontStyle.italic,
                            ),
                          ),
                          TextSpan(
                            text:
                                '— мероприятие, которое проводится ежедневно в течение недели или дольше.',
                          ),
                        ],
                      ),
                    ),
                  ),
                  const SizedBox(height: 32),

                  // 1. Мероприятие
                  _sectionHeading('Мероприятие'),
                  TextFormField(
                    controller: _titleCtrl,
                    style: inputTextStyle,
                    decoration: _fieldDecoration('Название мероприятия'),
                    validator: _requiredValidator,
                  ),
                  const SizedBox(height: 8),
                  TextFormField(
                    controller: _subtitleCtrl,
                    style: inputTextStyle,
                    decoration: _fieldDecoration('Подзаголовок'),
                  ),
                  const SizedBox(height: 8),
                  DropdownButtonFormField<String>(
                    initialValue: _category,
                    style: inputTextStyle,
                    icon: const Icon(
                      Icons.keyboard_arrow_down_rounded,
                      color: AppColors.textDark,
                      size: 22,
                    ),
                    decoration: _fieldDecoration('Категория'),
                    items: _categories
                        .map((c) => DropdownMenuItem(value: c, child: Text(c)))
                        .toList(),
                    onChanged: (v) => setState(() => _category = v),
                    validator: (v) => v == null ? 'Выберите категорию' : null,
                  ),
                  const SizedBox(height: 8),
                  DropdownButtonFormField<String>(
                    initialValue: _age,
                    style: inputTextStyle,
                    icon: const Icon(
                      Icons.keyboard_arrow_down_rounded,
                      color: AppColors.textDark,
                      size: 22,
                    ),
                    decoration: _fieldDecoration('Возраст'),
                    items: _ages
                        .map((a) => DropdownMenuItem(value: a, child: Text(a)))
                        .toList(),
                    onChanged: (v) => setState(() => _age = v),
                    validator: (v) => v == null ? 'Выберите возраст' : null,
                  ),
                  const SizedBox(height: 8),
                  TextFormField(
                    controller: _descCtrl,
                    style: inputTextStyle,
                    minLines: 4,
                    maxLines: 6,
                    decoration: _fieldDecoration(
                      'Описание мероприятия',
                      contentPadding: const EdgeInsets.fromLTRB(15, 12, 15, 12),
                    ),
                    validator: _requiredValidator,
                  ),
                  const SizedBox(height: 32),

                  // 2. Организатор
                  _sectionHeading('Организатор'),
                  TextFormField(
                    controller: _organizerCtrl,
                    style: inputTextStyle,
                    decoration:
                        _fieldDecoration('Имя или название организации'),
                    validator: _requiredValidator,
                  ),
                  const SizedBox(height: 8),
                  TextFormField(
                    controller: _contactNameCtrl,
                    style: inputTextStyle,
                    decoration: _fieldDecoration('ФИО ответственного лица'),
                    validator: _requiredValidator,
                  ),
                  const SizedBox(height: 8),
                  TextFormField(
                    controller: _phoneCtrl,
                    style: inputTextStyle,
                    keyboardType: TextInputType.phone,
                    decoration: _fieldDecoration('Телефон'),
                    validator: _requiredValidator,
                  ),
                  const SizedBox(height: 32),

                  // 3. Детали мероприятия
                  _sectionHeading('Детали мероприятия'),
                  _pickerField(
                    placeholder: 'Дата',
                    value: _eventDate == null
                        ? null
                        : NoyabrskTime.formatShortDate(_eventDate!),
                    iconAsset: AppIcons.calendar,
                    onTap: _pickDate,
                  ),
                  const SizedBox(height: 8),
                  _pickerField(
                    placeholder: 'Время начала',
                    value: _startTime == null ? null : _fmtTime(_startTime!),
                    iconAsset: AppIcons.clock,
                    onTap: () => _pickTime(isStart: true),
                  ),
                  const SizedBox(height: 8),
                  _pickerField(
                    placeholder: 'Время окончания',
                    value: _endTime == null ? null : _fmtTime(_endTime!),
                    iconAsset: AppIcons.clock,
                    onTap: () => _pickTime(isStart: false),
                  ),
                  if (_scheduleError != null)
                    Padding(
                      padding: const EdgeInsets.only(top: 6, left: 4),
                      child: Text(
                        _scheduleError!,
                        style: const TextStyle(
                          color: Colors.redAccent,
                          fontSize: 12,
                        ),
                      ),
                    ),
                  const SizedBox(height: 16),
                  Row(
                    children: [
                      _paymentPill(_PaymentOption.paid, 'Платно'),
                      const SizedBox(width: 8),
                      _paymentPill(_PaymentOption.free, 'Бесплатно'),
                      const SizedBox(width: 8),
                      _paymentPill(_PaymentOption.invitation, 'Пригласительный'),
                    ],
                  ),
                  if (_paymentOption == _PaymentOption.paid) ...[
                    const SizedBox(height: 8),
                    TextFormField(
                      controller: _priceCtrl,
                      style: inputTextStyle,
                      keyboardType: TextInputType.number,
                      decoration: _fieldDecoration('Цена'),
                      validator: (v) {
                        if (_paymentOption != _PaymentOption.paid) return null;
                        final numVal = int.tryParse((v ?? '').trim());
                        if (numVal == null || numVal <= 0) {
                          return 'Укажите стоимость больше 0';
                        }
                        return null;
                      },
                    ),
                  ],
                  const SizedBox(height: 32),

                  // 4. Данные о площадке
                  _sectionHeading('Данные о площадке'),
                  TextFormField(
                    controller: _addressCtrl,
                    style: inputTextStyle,
                    decoration: _fieldDecoration('Адрес площадки'),
                    validator: _requiredValidator,
                  ),
                  const SizedBox(height: 8),
                  TextFormField(
                    controller: _venueUrlCtrl,
                    style: inputTextStyle,
                    decoration: _fieldDecoration('Ссылка на площадку'),
                    validator: _optionalUrlValidator,
                  ),
                  const SizedBox(height: 8),
                  TextFormField(
                    controller: _ticketUrlCtrl,
                    style: inputTextStyle,
                    decoration: _fieldDecoration('Ссылка на билеты'),
                    validator: _optionalUrlValidator,
                  ),
                  const SizedBox(height: 24),

                  // Attach files card
                  InteractiveScale(
                    onTap: _pickFiles,
                    child: Container(
                      height: 64,
                      padding: const EdgeInsets.symmetric(horizontal: 16),
                      decoration: BoxDecoration(
                        color: _attachCardBg,
                        borderRadius: BorderRadius.circular(AppSpacing.radiusMd),
                      ),
                      child: Row(
                        children: [
                          Container(
                            width: 40,
                            height: 40,
                            decoration: BoxDecoration(
                              borderRadius: BorderRadius.circular(10),
                              border: Border.all(color: Colors.white, width: 1.5),
                            ),
                            alignment: Alignment.center,
                            child: const Icon(
                              Icons.add,
                              color: Colors.white,
                              size: 22,
                            ),
                          ),
                          const SizedBox(width: 12),
                          Expanded(
                            child: Column(
                              mainAxisAlignment: MainAxisAlignment.center,
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(
                                  _files.isEmpty
                                      ? 'Прикрепить'
                                      : 'Прикрепить (${_files.length}/$_maxFiles)',
                                  style: const TextStyle(
                                    fontFamily: AppTypography.fontFamily,
                                    color: Colors.white,
                                    fontSize: 16,
                                    height: 24 / 16,
                                    fontWeight: FontWeight.w600,
                                  ),
                                ),
                                const Text(
                                  'до 10 файлов, не более 20 мб каждый',
                                  style: TextStyle(
                                    fontFamily: AppTypography.fontFamily,
                                    color: Colors.white,
                                    fontSize: 10,
                                    height: 14 / 10,
                                    fontWeight: FontWeight.w400,
                                  ),
                                ),
                              ],
                            ),
                          ),
                        ],
                      ),
                    ),
                  ),
                  if (_fileError != null)
                    Padding(
                      padding: const EdgeInsets.only(top: 6, left: 4),
                      child: Text(
                        _fileError!,
                        style: const TextStyle(
                          color: Colors.redAccent,
                          fontSize: 12,
                        ),
                      ),
                    ),
                  ..._files.asMap().entries.map((entry) {
                    final file = entry.value;
                    final bytes = _fileSizes[file];
                    final sizeLabel = bytes == null
                        ? 'Размер неизвестен'
                        : '${(bytes / 1024).toStringAsFixed(1)} КБ';
                    return ListTile(
                      dense: true,
                      contentPadding: const EdgeInsets.symmetric(horizontal: 4),
                      title: Text(
                        file.name,
                        overflow: TextOverflow.ellipsis,
                        style: inputTextStyle,
                      ),
                      subtitle: Text(
                        sizeLabel,
                        style: const TextStyle(
                          fontSize: 10,
                          color: AppColors.textMuted,
                        ),
                      ),
                      trailing: IconButton(
                        icon: const AppSvgIcon(
                          AppIcons.close,
                          size: 18,
                          color: AppColors.textMuted,
                        ),
                        onPressed: () => setState(() {
                          final removed = _files.removeAt(entry.key);
                          _fileSizes.remove(removed);
                        }),
                      ),
                    );
                  }),
                  const SizedBox(height: 32),
                  PrimaryGradientButton(
                    label: 'Предложить мероприятие',
                    iconAsset: AppIcons.add,
                    height: 48,
                    fontSize: 12,
                    iconSize: 20,
                    loading: _isSubmitting,
                    onTap: _submit,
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
}
