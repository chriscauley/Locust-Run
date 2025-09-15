from django.http import JsonResponse
import datetime
import time

from .models import HourlyWeather, DailyWeather, Location

def weather(request, location_id=None):
    location = Location.objects.get(id=location_id)
    midnight = datetime.datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    timestamp = time.mktime(midnight.timetuple())
    hourly = HourlyWeather.objects.filter(
        location=location,
        timestamp__gte=timestamp,
    )
    return JsonResponse({
        'hourly': [{'timestamp': h.timestamp, **h.data} for h in hourly]
    })
