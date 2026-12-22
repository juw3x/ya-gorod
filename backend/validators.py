from datetime import datetime

from config import ALLOWED_AGE_RATINGS, ALLOWED_CATEGORIES, TIME_RE, is_safe_http_url


def _to_bool(value: object) -> bool:
    if isinstance(value, bool):
        return value
    if value is None:
        return False
    if isinstance(value, (int, float)):
        return value != 0
    return str(value).strip().lower() in ("true", "1", "yes", "on")


def validate_proposal_payload(data: dict) -> dict[str, str]:
    errors: dict[str, str] = {}

    def get_str(*keys: str) -> str:
        for k in keys:
            if k in data and data[k] is not None:
                return str(data[k]).strip()
        return ""

    if not get_str("title"):
        errors["title"] = "Укажите название мероприятия"
    if not get_str("organizer"):
        errors["organizer"] = "Укажите организатора"
    if not get_str("description"):
        errors["description"] = "Заполните описание"
    if not get_str("address", "venue_address", "venueAddress"):
        errors["address"] = "Укажите адрес проведения"
    if not get_str("contact_name", "contactName", "fio"):
        errors["contact_name"] = "Укажите ФИО контактного лица"
    if not get_str("phone", "contact_phone", "contactPhone"):
        errors["phone"] = "Укажите номер телефона"

    cat = get_str("category")
    if cat not in ALLOWED_CATEGORIES:
        errors["category"] = "Выберите категорию из списка"

    age = get_str("age_rating", "ageRating")
    if age not in ALLOWED_AGE_RATINGS:
        errors["age_rating"] = "Выберите возрастное ограничение"

    for field, keys in (
        ("venue_url", ("venue_url", "venueUrl", "map_url", "mapUrl")),
        ("ticket_url", ("ticket_url", "ticketUrl")),
    ):
        val = get_str(*keys)
        if val and not is_safe_http_url(val):
            errors[field] = "Ссылка должна начинаться с http:// или https://"

    is_free = _to_bool(data.get("is_free", data.get("isFree", False)))
    if not is_free:
        raw_price = data.get("price", data.get("min_price", data.get("minPrice")))
        try:
            if isinstance(raw_price, bool):
                raise ValueError("bool is not a price")
            price_val = int(raw_price)
            if price_val <= 0:
                errors["price"] = "Стоимость должна быть больше 0"
        except (TypeError, ValueError):
            errors["price"] = "Укажите корректную стоимость в рублях"

    stype = get_str("schedule_type", "scheduleType") or "single"
    if stype not in ("single", "multiple", "period"):
        errors["schedule_type"] = "Некорректный тип расписания"
    elif stype == "period":
        p_start = get_str("period_start", "periodStart")
        p_end = get_str("period_end", "periodEnd")
        try:
            d1 = datetime.strptime(p_start, "%Y-%m-%d").date()
            d2 = datetime.strptime(p_end, "%Y-%m-%d").date()
            if d2 < d1:
                errors["period"] = "Дата окончания не может быть раньше даты начала"
        except ValueError:
            errors["period"] = "Укажите корректные даты начала и окончания (ГГГГ-ММ-ДД)"
    else:
        sessions = data.get("sessions") or []
        if not sessions and get_str("date"):
            sessions = [
                {
                    "date": get_str("date"),
                    "startTime": get_str("startTime", "start_time"),
                    "endTime": get_str("endTime", "end_time"),
                }
            ]
        if not isinstance(sessions, list) or len(sessions) == 0:
            errors["sessions"] = "Добавьте хотя бы одну дату"
        else:
            for idx, s in enumerate(sessions):
                if not isinstance(s, dict):
                    errors[f"sessions.{idx}"] = "Некорректный формат сеанса"
                    continue
                d_str = str(s.get("date") or "").strip()
                try:
                    datetime.strptime(d_str, "%Y-%m-%d")
                except ValueError:
                    errors[f"sessions.{idx}.date"] = "Укажите корректную дату"
                st = str(s.get("startTime") or s.get("start_time") or "").strip()
                et = str(s.get("endTime") or s.get("end_time") or "").strip()
                if st and not TIME_RE.match(st):
                    errors[f"sessions.{idx}.startTime"] = "Формат времени: ЧЧ:ММ"
                if et:
                    if not TIME_RE.match(et):
                        errors[f"sessions.{idx}.endTime"] = "Формат времени: ЧЧ:ММ"
                    elif not st:
                        errors[f"sessions.{idx}.startTime"] = "При указании времени окончания нужно время начала"
                    elif et <= st:
                        errors[f"sessions.{idx}.endTime"] = "Время окончания должно быть позже начала"

    return errors
