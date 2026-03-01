from django.db import models
from django.contrib.auth.models import AbstractUser
from django.db.models import Sum
from simple_history.models import HistoricalRecords


class User(AbstractUser):
    ROLE_CHOICES = (
        ('ADMIN', 'Administrator'),
        ('MANAGER', 'Manager'),
        ('EMPLOYEE', 'Employee'),
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='EMPLOYEE')

    @property
    def is_manager_or_admin(self):
        return self.role in ['ADMIN', 'MANAGER'] or self.is_superuser


class TimeStampedModel(models.Model):
    """
    An abstract base class model that provides self-updating
    'created' and 'modified' fields.
    """
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True

class Asset(TimeStampedModel):
    """
    Concrete model inheriting from TimeStampedModel.
    """
    ASSET_TYPES = (
        ('LAPTOP', 'Laptop'),
        ('MONITOR', 'Monitor'),
        ('PHONE', 'Phone'),
        ('FURNITURE', 'Furniture'),
    )

    name = models.CharField(max_length=100)
    asset_type = models.CharField(max_length=20, choices=ASSET_TYPES)
    cost = models.DecimalField(max_digits=10, decimal_places=2) 
    assigned_to = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='assets')

    history = HistoricalRecords()
    
    def __str__(self):
        return f"{self.name} ({self.get_asset_type_display()})"


# Part 2
class MaintenanceLog(models.Model):
    """Tracks maintenance and repair history for each asset."""
    asset = models.ForeignKey(Asset, on_delete=models.CASCADE, related_name='maintenance_logs')
    service_date = models.DateField()
    description = models.TextField()
    cost = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"Maintenance on {self.asset.name} ({self.service_date})"