from django.db import models
from django.db.models import F, Q
from solar.companies import CHOICES


class Snapshot(models.Model):
    digest = models.CharField(max_length=64, primary_key=True)
    records = models.JSONField()
    audit = models.JSONField(default=dict)


class Installation(models.Model):
    city = models.CharField(max_length=20, choices=[("Minneapolis", "Minneapolis"), ("Saint Paul", "Saint Paul")])
    issued = models.DateField()
    finished = models.DateField()
    cost = models.FloatField(null=True, blank=True)
    residential = models.BooleanField()
    installer = models.CharField(max_length=40, choices=[(v, v) for v in CHOICES], default=CHOICES[0])
    source_id = models.IntegerField(null=True, unique=True)
    active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(finished__gte=F("issued")), name="dates_in_order"),
            models.CheckConstraint(condition=Q(cost__isnull=True) | Q(cost__gt=0), name="positive_cost"),
        ]


class Release(models.Model):
    created = models.DateTimeField(auto_now_add=True)
    fingerprint = models.CharField(max_length=64)
    report = models.JSONField()
    artifact = models.BinaryField()
    active = models.BooleanField(default=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["active"], condition=Q(active=True), name="one_active_model")]


class Prediction(models.Model):
    owner = models.ForeignKey("auth.User", on_delete=models.CASCADE)
    release = models.ForeignKey(Release, on_delete=models.PROTECT)
    inputs = models.JSONField()
    days = models.FloatField()
    created = models.DateTimeField(auto_now_add=True)
