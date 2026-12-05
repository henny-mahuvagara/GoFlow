from decimal import Decimal
import random
from django.conf import settings
from django.db import models
from django.utils import timezone


def generate_otp_pin():
    """Generate a 4-digit ride start OTP PIN."""
    return f"{random.randint(1000, 9999)}"


class Captain(models.Model):
    """Represents a GoFlow Captain (Bike, Auto, Car, or Parcel partner)."""

    VEHICLE_CHOICES = [
        ("GoBike", "GoBike"),
        ("GoAuto", "GoAuto"),
        ("GoCar", "GoCar"),
        ("GoParcel", "GoParcel"),
    ]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="captain_profile",
    )
    full_name = models.CharField(max_length=100)
    phone = models.CharField(max_length=15)
    vehicle_type = models.CharField(max_length=20, choices=VEHICLE_CHOICES, default="GoBike")
    vehicle_model = models.CharField(max_length=80, default="Honda Activa 6G")
    vehicle_number = models.CharField(max_length=25, default="KA-01-GF-1024")
    license_number = models.CharField(max_length=40, blank=True, default="DL-GF-2026-001")
    rating = models.DecimalField(max_digits=3, decimal_places=2, default=Decimal("4.85"))
    total_rides = models.PositiveIntegerField(default=128)
    total_earnings = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    is_online = models.BooleanField(default=True)
    is_verified = models.BooleanField(default=True)
    current_lat = models.FloatField(default=12.9716)
    current_lng = models.FloatField(default=77.5946)
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"{self.full_name} ({self.vehicle_type} - {self.vehicle_number})"


class Ride(models.Model):
    """Represents a GoFlow Ride or Parcel Delivery booking."""

    SERVICE_CHOICES = [
        ("ride", "Ride"),
        ("parcel", "Parcel"),
    ]

    PAYMENT_CHOICES = [
        ("cash", "Cash"),
        ("wallet", "GoFlow Wallet"),
        ("upi", "UPI"),
        ("card", "Card"),
    ]

    PAYMENT_STATUS_CHOICES = [
        ("pending", "Pending"),
        ("paid", "Paid"),
        ("refunded", "Refunded"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="rides",
        null=True,
        blank=True,
    )
    captain = models.ForeignKey(
        Captain,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_rides",
    )

    customer_name = models.CharField(max_length=100)
    phone = models.CharField(max_length=15)
    pickup_location = models.CharField(max_length=200)
    destination = models.CharField(max_length=200)
    ride_type = models.CharField(max_length=50)
    status = models.CharField(max_length=50, default="Requested")

    service_category = models.CharField(max_length=20, choices=SERVICE_CHOICES, default="ride")
    pickup_lat = models.FloatField(null=True, blank=True)
    pickup_lng = models.FloatField(null=True, blank=True)
    dest_lat = models.FloatField(null=True, blank=True)
    dest_lng = models.FloatField(null=True, blank=True)

    distance_km = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal("3.50"))
    estimated_duration_min = models.PositiveIntegerField(default=12)

    base_fare = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal("25.00"))
    distance_fare = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal("30.00"))
    surge_multiplier = models.DecimalField(max_digits=4, decimal_places=2, default=Decimal("1.00"))
    discount_amount = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal("0.00"))
    tip_amount = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal("0.00"))
    total_fare = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal("55.00"))

    payment_method = models.CharField(max_length=20, choices=PAYMENT_CHOICES, default="cash")
    payment_status = models.CharField(max_length=20, choices=PAYMENT_STATUS_CHOICES, default="pending")
    promo_code = models.CharField(max_length=30, blank=True, default="")
    otp_pin = models.CharField(max_length=4, default=generate_otp_pin)
    scheduled_for = models.DateTimeField(null=True, blank=True)
    cancellation_reason = models.CharField(max_length=200, blank=True, default="")

    # Parcel delivery details
    receiver_name = models.CharField(max_length=100, blank=True, default="")
    receiver_phone = models.CharField(max_length=15, blank=True, default="")
    package_type = models.CharField(max_length=50, blank=True, default="")
    package_weight_kg = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    delivery_notes = models.CharField(max_length=250, blank=True, default="")

    # Post-ride rating & review
    rating = models.PositiveSmallIntegerField(null=True, blank=True)
    review_tags = models.CharField(max_length=255, blank=True, default="")
    review_comment = models.TextField(blank=True, default="")

    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.customer_name} - {self.ride_type} (#{self.pk})"


class UserProfile(models.Model):
    """Extended profile holding avatar, wallet balance, GoCoins, and rider preferences."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    profile_image = models.ImageField(
        upload_to="profile_images/",
        default="profile_images/default.png",
        blank=True,
        null=True,
    )
    full_name = models.CharField(max_length=120, blank=True, default="")
    phone = models.CharField(max_length=15, blank=True, default="")
    wallet_balance = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("250.00"))
    go_coins = models.PositiveIntegerField(default=100)
    referral_code = models.CharField(max_length=20, blank=True, default="")
    preferred_payment = models.CharField(max_length=20, default="cash")

    def save(self, *args, **kwargs):
        if not self.referral_code and self.user_id:
            clean_name = "".join(ch for ch in self.user.username.upper() if ch.isalnum())[:5] or "FLOW"
            self.referral_code = f"{clean_name}{100 + self.user_id}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.user.username}'s Profile"


class WalletTransaction(models.Model):
    """Audit ledger for GoFlow Wallet credits and debits."""

    TX_TYPE_CHOICES = [
        ("credit", "Credit"),
        ("debit", "Debit"),
    ]

    CATEGORY_CHOICES = [
        ("topup", "Wallet Top-up"),
        ("ride_payment", "Ride Payment"),
        ("refund", "Refund"),
        ("coin_reward", "Coin Reward"),
        ("pass_purchase", "Power Pass Purchase"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="wallet_transactions",
    )
    ride = models.ForeignKey(
        Ride,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="wallet_transactions",
    )
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    tx_type = models.CharField(max_length=10, choices=TX_TYPE_CHOICES)
    category = models.CharField(max_length=30, choices=CATEGORY_CHOICES, default="topup")
    description = models.CharField(max_length=200)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return f"{self.user.username} {self.tx_type} ₹{self.amount}"


class Coupon(models.Model):
    """Promo codes and offers for GoFlow rides & parcels."""

    DISCOUNT_TYPES = [
        ("percent", "Percentage"),
        ("flat", "Flat Amount"),
    ]

    code = models.CharField(max_length=30, unique=True)
    title = models.CharField(max_length=100)
    description = models.CharField(max_length=220)
    discount_type = models.CharField(max_length=15, choices=DISCOUNT_TYPES, default="percent")
    discount_value = models.DecimalField(max_digits=8, decimal_places=2)
    max_discount = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal("50.00"))
    min_fare = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal("30.00"))
    applicable_tier = models.CharField(max_length=30, default="all")
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.code} - {self.title}"


class UserPass(models.Model):
    """Active or historical GoFlow Power Pass subscription for a rider."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="passes",
    )
    plan_code = models.CharField(max_length=30)
    plan_name = models.CharField(max_length=80)
    price = models.DecimalField(max_digits=8, decimal_places=2)
    discount_percent = models.PositiveSmallIntegerField(default=15)
    applicable_tier = models.CharField(max_length=30, default="all")
    rides_remaining = models.PositiveIntegerField(default=20)
    purchased_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    is_active = models.BooleanField(default=True)

    @property
    def is_valid(self):
        return self.is_active and self.rides_remaining > 0 and self.expires_at > timezone.now()

    def __str__(self):
        return f"{self.user.username} - {self.plan_name}"


class SavedPlace(models.Model):
    """Saved Home, Work, or Favorite places for 1-tap booking."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="saved_places",
    )
    label = models.CharField(max_length=40)
    address = models.CharField(max_length=200)
    lat = models.FloatField(default=12.9716)
    lng = models.FloatField(default=77.5946)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["label", "-created_at"]

    def __str__(self):
        return f"{self.user.username} - {self.label}: {self.address}"


class EmergencyContact(models.Model):
    """Trusted emergency contacts for SOS sharing."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="emergency_contacts",
    )
    name = models.CharField(max_length=100)
    phone = models.CharField(max_length=15)
    relation = models.CharField(max_length=50, default="Family")
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"{self.name} ({self.relation})"


class SafetyAlert(models.Model):
    """Logged SOS emergency alerts triggered during a ride."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="safety_alerts",
    )
    ride = models.ForeignKey(
        Ride,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="safety_alerts",
    )
    location_text = models.CharField(max_length=200, blank=True, default="")
    note = models.CharField(max_length=250, default="Emergency SOS triggered by rider")
    status = models.CharField(max_length=30, default="Active")
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"SOS #{self.pk} - {self.user.username} ({self.status})"


class SupportTicket(models.Model):
    """Customer help & support requests."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="support_tickets",
    )
    ride = models.ForeignKey(
        Ride,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="support_tickets",
    )
    category = models.CharField(max_length=60, default="Ride & Fare")
    subject = models.CharField(max_length=140)
    message = models.TextField()
    status = models.CharField(max_length=30, default="Open")
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Ticket #{self.pk}: {self.subject}"
