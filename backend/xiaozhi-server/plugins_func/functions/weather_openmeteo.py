"""Open-Meteo forecast adapter (personal/non-commercial endpoint).

API docs: https://open-meteo.com/en/docs and /en/docs/geocoding-api
"""
import re
import httpx

WMO = {
    0: "晴", 1: "大部晴朗", 2: "多云", 3: "阴", 45: "雾", 48: "雾凇",
    51: "小毛毛雨", 53: "毛毛雨", 55: "强毛毛雨", 56: "轻微冻毛毛雨",
    57: "冻毛毛雨", 61: "小雨", 63: "中雨", 65: "大雨", 66: "轻微冻雨",
    67: "冻雨", 71: "小雪", 73: "中雪", 75: "大雪", 77: "米雪",
    80: "小阵雨", 81: "中阵雨", 82: "强阵雨", 85: "小阵雪", 86: "强阵雪",
    95: "雷雨", 96: "雷雨伴小冰雹", 99: "雷雨伴强冰雹",
}


async def resolve_city(client, location):
    """Try the full Chinese city name first, avoiding same-name villages/islands."""
    name = location.strip()
    chinese = bool(re.fullmatch(r"[\u4e00-\u9fff]{2,12}", name))
    queries = [name + "市", name] if chinese and not name.endswith(("市", "区", "县", "省")) else [name]
    for query in queries:
        params = {"name": query, "count": 10, "language": "zh"}
        if chinese:
            params["countryCode"] = "CN"
        response = await client.get("https://geocoding-api.open-meteo.com/v1/search", params=params)
        response.raise_for_status()
        results = response.json().get("results", [])
        if results:
            return max(results, key=lambda c: (
                c.get("name", "").removesuffix("市") == name.removesuffix("市"),
                c.get("population", 0) or 0,
            ))
    return None


def format_report(city, data):
    current, daily = data.get("current", {}), data.get("daily", {})
    dates = daily.get("time", [])
    if not current.get("time") or not dates:
        raise ValueError("Weather response has no current time or daily forecast")
    name = " · ".join(dict.fromkeys(filter(None, [city.get("country"), city.get("admin1"), city.get("name")])))
    def number(value, unit):
        return "暂无数据" if value is None else f"{value}{unit}"
    lines = [f"查询地点：{name}", "数据来源：Open-Meteo（数值天气预报，CC BY 4.0）",
             f"当地数据时间：{current['time']}，时区：{data.get('timezone', city.get('timezone', '当地时间'))}",
             f"当前天气估算：{WMO.get(current.get('weather_code'), '未知')}，"
             f"气温{number(current.get('temperature_2m'), '℃')}，"
             f"体感{number(current.get('apparent_temperature'), '℃')}，"
             f"湿度{number(current.get('relative_humidity_2m'), '%')}，"
             f"风速{number(current.get('wind_speed_10m'), '米/秒')}", "未来7天预报："]
    def value(key, i):
        values = daily.get(key, [])
        return values[i] if i < len(values) else None
    for i, date in enumerate(dates[:7]):
        lines.append(f"{date}：{WMO.get(value('weather_code', i), '未知')}，"
                     f"最低{number(value('temperature_2m_min', i), '℃')}，"
                     f"最高{number(value('temperature_2m_max', i), '℃')}，"
                     f"最大降水概率{number(value('precipitation_probability_max', i), '%')}，"
                     f"最大风速{number(value('wind_speed_10m_max', i), '米/秒')}")
    lines.append("按用户询问的日期简洁播报，不要编造缺失信息；预报不等于实时实测或官方预警。")
    return "\n".join(lines)


async def fetch_openmeteo_report(location):
    async with httpx.AsyncClient(
        timeout=httpx.Timeout(5.0, connect=3.0),
        transport=httpx.AsyncHTTPTransport(retries=1),
    ) as client:
        city = await resolve_city(client, location)
        if city is None:
            return f"未找到地点“{location}”，请确认城市名；不要编造天气。"
        response = await client.get("https://api.open-meteo.com/v1/forecast", params={
            "latitude": city["latitude"], "longitude": city["longitude"],
            "current": "temperature_2m,apparent_temperature,relative_humidity_2m,weather_code,wind_speed_10m",
            "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,wind_speed_10m_max",
            "timezone": city.get("timezone", "auto"), "forecast_days": 7,
            "wind_speed_unit": "ms",
        })
        response.raise_for_status()
        return format_report(city, response.json())
