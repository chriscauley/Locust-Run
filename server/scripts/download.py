import _setup

from django.contrib.gis.geos import Point
from django.utils import timezone
from retry_requests import retry
import requests_cache
import openmeteo_requests
import json
import datetime
import time

from weather.models import Location, HourlyWeather, DailyWeather
from unrest.utils import curl


def get_willy():
    location, new = Location.objects.get_or_create(name="West Philadelphia", willy_id=160137, latlon=Point(39.9600, -75.2249))
    if new:
        print('New Location:', location)
    willy = f'https://www.willyweather.com/graphs.html?graph=outlook:1,location:{location.willy_id},series=order:0,id:sunrisesunset,type:forecast,series=order:1,id:uv,type:forecast,series=order:2,id:temperature,type:forecast'

    html = curl(willy, force=True)
    data = json.loads(html.split('"forecastGraphs":')[1].split(',"observationalGraphs"')[0])
    for key, item in data.items():
        for group in item['dataConfig']['series']['groups']:
            last_time = None
            if key == 'sunrisesunset':
                date = datetime.datetime.fromtimestamp(group['points'][0]['x']).date()
                weather, new = DailyWeather.objects.get_or_create(
                    location=location,
                    date=date,
                    defaults={'data': {}},
                )
                weather.data.update({point['type']: point['x'] for point in group['points']})
                weather.save()
                continue

            for point in group['points']:
                weather, new = HourlyWeather.objects.get_or_create(
                    location=location,
                    timestamp=point['x'],
                    defaults={'data': {}},
                )
                weather.data.update({key: point['y']})
                weather.save()

def get_meteo():
    # TODO meteo supports multiple locations at once. Use this to optimize query and avoid having to pay for a higher tier
    cache_session = requests_cache.CachedSession('.cache', expire_after = 3600)
    retry_session = retry(cache_session, retries = 5, backoff_factor = 0.2)
    openmeteo = openmeteo_requests.Client(session = retry_session)
    location, new = Location.objects.get_or_create(name="West Philadelphia", willy_id=160137, latlon=Point(39.9600, -75.2249))
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": location.latlon[0],
        "longitude": location.latlon[1],
        "hourly": ["temperature_2m", "relative_humidity_2m", "dew_point_2m", "apparent_temperature"],
    }
    response = openmeteo.weather_api(url, params=params)[0] # no idea why this is a list
    hourly = response.Hourly()
    start = datetime.datetime.fromtimestamp(hourly.Time())
    if start.minute >= 30:
        start += datetime.timedelta(hours=1)
    start = start.replace(second=0, microsecond=0, minute=0)
    timestamp = int(time.mktime(start.timetuple()))
    temperature = hourly.Variables(0).ValuesAsNumpy()
    humidity = hourly.Variables(1).ValuesAsNumpy()
    dew = hourly.Variables(2).ValuesAsNumpy()
    feel = hourly.Variables(3).ValuesAsNumpy()
    for i in range(len(temperature)):
        HourlyWeather.update(
            location=location,
            timestamp=timestamp + i * 3600,
            data={
                'temperature': round(temperature[i]),
                'humidity': int(humidity[i]),
                'dewpoint': round(dew[i]),
                'realfeel': round(feel[i]),
            }
        )


    # print(temperature)

if __name__ == '__main__':
    get_meteo()
    get_willy()
