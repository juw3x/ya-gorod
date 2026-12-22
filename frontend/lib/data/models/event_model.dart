import '../../core/network/api_client.dart';

enum ScheduleType { single, multiple, period }

class EventSession {
  final DateTime date;
  final String? startTime;
  final String? endTime;

  const EventSession({
    required this.date,
    this.startTime,
    this.endTime,
  });

  factory EventSession.fromJson(Map<String, dynamic> json) => EventSession(
        date: DateTime.parse(json['date'].toString()),
        startTime: (json['startTime'] ?? json['start_time'])?.toString(),
        endTime: (json['endTime'] ?? json['end_time'])?.toString(),
      );

  static EventSession? tryFromJson(Map<String, dynamic> json) {
    final rawDate = json['date']?.toString();
    if (rawDate == null || rawDate.trim().isEmpty) return null;
    final parsedDate = DateTime.tryParse(rawDate.trim());
    if (parsedDate == null) return null;
    return EventSession(
      date: parsedDate,
      startTime: (json['startTime'] ?? json['start_time'])?.toString(),
      endTime: (json['endTime'] ?? json['end_time'])?.toString(),
    );
  }

  bool isCompleted(DateTime noyabrskNow) {
    if (endTime != null && endTime!.contains(':')) {
      final parts = endTime!.split(':');
      if (parts.length >= 2) {
        final hour = int.tryParse(parts[0].trim());
        final minute = int.tryParse(parts[1].trim());
        if (hour != null &&
            minute != null &&
            hour >= 0 &&
            hour < 24 &&
            minute >= 0 &&
            minute < 60) {
          final endDateTime = DateTime(
            date.year,
            date.month,
            date.day,
            hour,
            minute,
          );
          return noyabrskNow.isAfter(endDateTime);
        }
      }
    }
    final nextMidnight = DateTime(date.year, date.month, date.day + 1);
    return noyabrskNow.isAfter(nextMidnight) ||
        noyabrskNow.isAtSameMomentAs(nextMidnight);
  }
}

class EventModel {
  final String id;
  final String title;
  final String category;
  final String ageRating;
  final String venueName;
  final String venueAddress;
  final String? mapUrl;
  final String? ticketUrl;
  final String description;
  final String? coverUrl;
  final String? videoUrl;
  final List<String> galleryUrls;
  final bool isFree;
  final int? minPrice;
  final String? priceLabel;
  final ScheduleType scheduleType;
  final List<EventSession> sessions;
  final DateTime? periodStart;
  final DateTime? periodEnd;

  const EventModel({
    required this.id,
    required this.title,
    required this.category,
    required this.ageRating,
    required this.venueName,
    required this.venueAddress,
    this.mapUrl,
    this.ticketUrl,
    required this.description,
    this.coverUrl,
    this.videoUrl,
    this.galleryUrls = const [],
    this.isFree = false,
    this.minPrice,
    this.priceLabel,
    required this.scheduleType,
    this.sessions = const [],
    this.periodStart,
    this.periodEnd,
  });

  factory EventModel.fromJson(Map<String, dynamic> json) {
    final typeStr = (json['schedule_type'] ?? 'single').toString();
    final scheduleType = switch (typeStr) {
      'multiple' => ScheduleType.multiple,
      'period' => ScheduleType.period,
      _ => ScheduleType.single,
    };

    final rawSessions = (json['sessions'] as List?) ?? const [];
    final rawGallery = (json['gallery_urls'] as List?) ?? const [];

    return EventModel(
      id: json['id'].toString(),
      title: json['title'] ?? '',
      category: json['category'] ?? 'Другое',
      ageRating: json['age_rating'] ?? '0+',
      venueName: json['venue_name'] ?? '',
      venueAddress: json['venue_address'] ?? '',
      mapUrl: json['map_url'],
      ticketUrl: json['ticket_url'],
      description: json['description'] ?? '',
      coverUrl: ApiClient.resolveMediaUrl(json['cover_url']),
      videoUrl: ApiClient.resolveMediaUrl(json['video_url']),
      galleryUrls: rawGallery
          .map((e) => ApiClient.resolveMediaUrl(e.toString()))
          .whereType<String>()
          .toList(),
      isFree: json['is_free'] == true,
      minPrice: json['min_price'] is int
          ? json['min_price']
          : int.tryParse('${json['min_price']}'),
      priceLabel: json['price_label']?.toString(),
      scheduleType: scheduleType,
      sessions: rawSessions
          .whereType<Map>()
          .map((e) => EventSession.tryFromJson(Map<String, dynamic>.from(e)))
          .whereType<EventSession>()
          .toList(),
      periodStart: json['period_start'] != null
          ? DateTime.tryParse(json['period_start'])
          : null,
      periodEnd: json['period_end'] != null
          ? DateTime.tryParse(json['period_end'])
          : null,
    );
  }

  /// Всегда возвращает читаемую категорию для бейджа на карточке и экране события.
  String get displayCategory {
    final c = category.trim();
    if (c.isNotEmpty && c.toLowerCase() != 'другое') {
      return c.toUpperCase();
    }
    final t = '$title $description'.toLowerCase();
    if (t.contains('спектакл') || t.contains('театр')) return 'СПЕКТАКЛЬ';
    if (t.contains('концерт') || t.contains('музык') || t.contains('композиц')) {
      return 'КОНЦЕРТ';
    }
    if (t.contains('кино') || t.contains('фильм') || t.contains('мультфильм')) {
      return 'КИНО';
    }
    if (t.contains('выставк') || t.contains('музей')) return 'ВЫСТАВКА';
    if (t.contains('мастер-класс') || t.contains('мастер класс')) {
      return 'МАСТЕР-КЛАСС';
    }
    if (t.contains('фестивал')) return 'ФЕСТИВАЛЬ';
    if (t.contains('спорт') || t.contains('турнир') || t.contains('матч')) {
      return 'СПОРТ';
    }
    if (t.contains('экскурс')) return 'ЭКСКУРСИЯ';
    if (t.contains('ярмарк')) return 'ЯРМАРКА';
    return 'МЕРОПРИЯТИЕ';
  }

  /// Извлекает минимальную цену из поля minPrice или из строки «Билеты: ...» в описании.
  int? get effectiveMinPrice {
    if (minPrice != null && minPrice! > 0) return minPrice;
    final normalized = description.replaceAll('\u00A0', ' ');
    final ticketLine = RegExp(
      r'Билеты\s*:\s*([^\n]+)',
      caseSensitive: false,
    ).firstMatch(normalized);
    final source = ticketLine?.group(1) ?? normalized;
    final priceMatch = RegExp(
      r'(?:от\s*)?(\d[\d\s]{1,6})\s*(?:₽|руб\.?)',
      caseSensitive: false,
    ).firstMatch(source);
    if (priceMatch != null) {
      final parsed = int.tryParse(
        priceMatch.group(1)!.replaceAll(RegExp(r'\s+'), ''),
      );
      if (parsed != null && parsed > 0) return parsed;
    }
    return null;
  }

  /// Возвращает цену для билетного бейджа: конкретная сумма, «Бесплатно» или «По пригласительным».
  String? get displayPrice {
    if (isFree) return 'Бесплатно';
    final label = priceLabel?.trim();
    if (label != null && label.isNotEmpty) {
      final lower = label.toLowerCase();
      if (lower.contains('бесплат')) return 'Бесплатно';
      if (lower.contains('приглас')) return 'По пригласительным';
      if (!lower.contains('платн')) return label;
    }
    final price = effectiveMinPrice;
    if (price != null && price > 0) return 'от $price ₽';

    final descLower = description.toLowerCase();
    if (descLower.contains('билеты: бесплат') ||
        descLower.contains('вход свободный') ||
        descLower.contains('вход бесплатный')) {
      return 'Бесплатно';
    }
    if (descLower.contains('по пригласительн')) {
      return 'По пригласительным';
    }
    return null;
  }

  String get formattedPrice => displayPrice ?? 'По запросу';
}
