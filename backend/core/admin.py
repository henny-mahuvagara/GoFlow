from django.contrib import admin
from .models import (
    Captain,
    Coupon,
    EmergencyContact,
    Ride,
    SafetyAlert,
    SavedPlace,
    SupportTicket,
    UserPass,
    UserProfile,
    WalletTransaction,
)


@admin.register(Ride)
class RideAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "customer_name",
        "ride_type",
        "service_category",
        "status",
        "total_fare",
        "payment_method",
        "otp_pin",
        "created_at",
    )
    list_filter = ("status", "ride_type", "service_category", "payment_method")
    search_fields = ("customer_name", "phone", "pickup_location", "destination", "promo_code")


@admin.register(Captain)
class CaptainAdmin(admin.ModelAdmin):
    list_display = ("full_name", "vehicle_type", "vehicle_number", "rating", "total_rides", "is_online")
    list_filter = ("vehicle_type", "is_online", "is_verified")
    search_fields = ("full_name", "vehicle_number", "phone")


admin.site.register(UserProfile)
admin.site.register(WalletTransaction)
admin.site.register(Coupon)
admin.site.register(UserPass)
admin.site.register(SavedPlace)
admin.site.register(EmergencyContact)
admin.site.register(SafetyAlert)
admin.site.register(SupportTicket)
