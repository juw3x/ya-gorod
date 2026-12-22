import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:ya_gorod/core/theme/app_theme.dart';
import 'package:ya_gorod/core/utils/noyabrsk_time.dart';
import 'package:ya_gorod/data/models/event_model.dart';
import 'package:ya_gorod/features/not_found/not_found_screen.dart';

void main() {
  test('EventModel formats free and paid prices correctly', () {
    const freeEvent = EventModel(
      id: '1',
      title: 'Выставка',
      category: 'Выставка',
      ageRating: '0+',
      venueName: 'Музей',
      venueAddress: 'ул. Советская, 82',
      description: 'Описание',
      isFree: true,
      scheduleType: ScheduleType.single,
    );

    const paidEvent = EventModel(
      id: '2',
      title: 'Концерт',
      category: 'Концерт',
      ageRating: '12+',
      venueName: 'ДК Русь',
      venueAddress: 'ул. Советская, 79',
      description: 'Описание',
      minPrice: 500,
      scheduleType: ScheduleType.single,
    );

    expect(freeEvent.formattedPrice, 'Бесплатно');
    expect(paidEvent.formattedPrice, 'от 500 ₽');
  });

  test('EventSession.isCompleted detects finished sessions and handles invalid endTime', () {
    final session = EventSession(
      date: DateTime(2026, 11, 19),
      startTime: '18:00',
      endTime: '20:00',
    );
    final brokenTime = EventSession(
      date: DateTime(2026, 11, 19),
      startTime: '18:00',
      endTime: 'ab:cd',
    );

    expect(session.isCompleted(DateTime(2026, 11, 19, 19, 30)), isFalse);
    expect(session.isCompleted(DateTime(2026, 11, 19, 20, 1)), isTrue);
    expect(brokenTime.isCompleted(DateTime(2026, 11, 19, 23, 0)), isFalse);
    expect(brokenTime.isCompleted(DateTime(2026, 11, 20, 0, 0)), isTrue);
  });

  test('EventSession.tryFromJson skips malformed dates safely', () {
    expect(EventSession.tryFromJson({'date': 'not-a-date'}), isNull);
    expect(EventSession.tryFromJson({'date': ''}), isNull);
    final valid = EventSession.tryFromJson({'date': '2026-12-25', 'start_time': '19:00'});
    expect(valid, isNotNull);
    expect(valid!.startTime, '19:00');
  });

  test('AppFormatters validates HTTP URIs, source domains, and dates', () {
    expect(AppFormatters.tryParseHttpUri('javascript:alert(1)'), isNull);
    expect(AppFormatters.tryParseHttpUri('https://'), isNull);
    expect(AppFormatters.tryParseHttpUri('https://example.com/news'), isNotNull);

    expect(AppFormatters.extractSourceDomain(''), '');
    expect(AppFormatters.extractSourceDomain('not-a-url'), '');
    expect(AppFormatters.extractSourceDomain('https://www.rus-noyabrsk.ru/afisha'), 'Rus-noyabrsk.ru');

    expect(AppFormatters.formatNewsDateLabel('32.01'), '32.01');
  });

  test('NoyabrskTime formats short date', () {
    expect(NoyabrskTime.formatShortDate(DateTime(2026, 11, 5)), '05.11.2026');
  });

  testWidgets('NotFoundScreen renders 404 message and button', (tester) async {
    await tester.pumpWidget(const MaterialApp(home: NotFoundScreen()));

    expect(find.text('404'), findsOneWidget);
    expect(find.text('Страница не найдена'), findsOneWidget);
    expect(find.text('На главную'), findsOneWidget);
  });
}
