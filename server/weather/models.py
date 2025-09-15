from django.contrib.gis.db import models

class Location(models.Model):
    willy_id = models.IntegerField()
    name = models.CharField(max_length=256)
    latlon = models.PointField()
    def __str__(self):
        return self.name

class DailyWeather(models.Model):
    date = models.DateField()
    location = models.ForeignKey(Location, on_delete=models.CASCADE)
    data = models.JSONField()

class HourlyWeather(models.Model):
    timestamp = models.IntegerField()
    location = models.ForeignKey(Location, on_delete=models.CASCADE)
    data = models.JSONField()
    class Meta:
        ordering = ['timestamp']
    @classmethod
    def update(cls, location, timestamp, data):
        weather, new = cls.objects.get_or_create(location=location, timestamp=timestamp, defaults={'data': {}})
        for key, value in data.items():
            if weather.data.get(key) != value:
                weather.data.update(data)
                weather.save()
                return
