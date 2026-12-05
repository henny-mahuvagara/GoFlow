from datetime import timedelta
from decimal import Decimal, ROUND_HALF_UP
import hashlib
import math

from django.db import transaction
from django.utils import timezone

from .models import Captain, Coupon, UserPass, UserProfile, WalletTransaction


# Vehicle tier pricing configuration (Rapido-style transparent tariff)
TIER_CONFIG = {
    "GoBike": {
        "key": "bike",
        "title": "GoBike",
        "subtitle": "Quick & economical",
        "capacity": "1 Seat",
        "eta_min": 2,
        "base_fare": Decimal("20.00"),
        "per_km": Decimal("7.50"),
        "speed_kmh": 28,
        "min_fare": Decimal("25.00"),
        "service_category": "ride",
    },
    "GoAuto": {
        "key": "auto",
        "title": "GoAuto",
        "subtitle": "Easy city transit",
        "capacity": "3 Seats",
        "eta_min": 4,
        "base_fare": Decimal("30.00"),
        "per_km": Decimal("12.00"),
        "speed_kmh": 22,
        "min_fare": Decimal("40.00"),
        "service_category": "ride",
    },
    "GoCar": {
        "key": "car",
        "title": "GoCar",
        "subtitle": "Comfortable AC ride",
        "capacity": "4 Seats",
        "eta_min": 5,
        "base_fare": Decimal("50.00"),
        "per_km": Decimal("16.50"),
        "speed_kmh": 24,
        "min_fare": Decimal("70.00"),
        "service_category": "ride",
    },
    "GoParcel": {
        "key": "parcel",
        "title": "GoParcel",
        "subtitle": "Instant city parcel delivery",
        "capacity": "Up to 10 kg",
        "eta_min": 3,
        "base_fare": Decimal("28.00"),
        "per_km": Decimal("9.50"),
        "speed_kmh": 26,
        "min_fare": Decimal("35.00"),
        "service_category": "parcel",
    },
}

PASS_PLANS = {
    "BIKE_PASS_30": {
        "code": "BIKE_PASS_30",
        "name": "GoBike Commuter Pass",
        "price": Decimal("99.00"),
        "discount_percent": 20,
        "applicable_tier": "GoBike",
        "rides": 25,
        "days": 30,
        "badge": "Most Popular",
        "perks": [
            "Flat 20% off on 25 GoBike rides",
            "Zero peak-hour convenience fee",
            "Priority Captain matching",
        ],
    },
    "AUTO_PASS_30": {
        "code": "AUTO_PASS_30",
        "name": "GoAuto Saver Pass",
        "price": Decimal("149.00"),
        "discount_percent": 15,
        "applicable_tier": "GoAuto",
        "rides": 20,
        "days": 30,
        "badge": "Best Value",
        "perks": [
            "Flat 15% off on 20 GoAuto rides",
            "Instant Captain re-assignment",
            "Free cancellation on 3 rides/month",
        ],
    },
    "ALL_ACCESS_30": {
        "code": "ALL_ACCESS_30",
        "name": "GoFlow Super Pass",
        "price": Decimal("249.00"),
        "discount_percent": 18,
        "applicable_tier": "all",
        "rides": 30,
        "days": 30,
        "badge": "All Tiers + Parcel",
        "perks": [
            "18% off across GoBike, GoAuto, GoCar & GoParcel",
            "Earn 2x GoCoins on every trip",
            "Priority 24/7 support desk",
        ],
    },
}

CITY_LANDMARKS = [
    {"name": "MG Road Metro Station", "lat": 12.9756, "lng": 77.6066},
    {"name": "Indiranagar 100ft Road", "lat": 12.9784, "lng": 77.6408},
    {"name": "Koramangala 4th Block", "lat": 12.9352, "lng": 77.6245},
    {"name": "Majestic Railway Station", "lat": 12.9767, "lng": 77.5713},
    {"name": "Electronic City Phase 1", "lat": 12.8452, "lng": 77.6602},
    {"name": "Whitefield Tech Park (ITPL)", "lat": 12.9855, "lng": 77.7363},
    {"name": "Kempegowda International Airport", "lat": 13.1986, "lng": 77.7066},
    {"name": "HSR Layout Sector 2", "lat": 12.9121, "lng": 77.6446},
]

DEFAULT_CAPTAINS = [
    {
        "full_name": "Rohan Verma",
        "phone": "9845011223",
        "vehicle_type": "GoBike",
        "vehicle_model": "Honda Activa 6G",
        "vehicle_number": "KA-01-GF-4821",
        "rating": Decimal("4.92"),
        "total_rides": 412,
        "current_lat": 12.9735,
        "current_lng": 77.5982,
    },
    {
        "full_name": "Suresh Kumar",
        "phone": "9845022334",
        "vehicle_type": "GoAuto",
        "vehicle_model": "Bajaj RE Compact",
        "vehicle_number": "KA-03-AT-7719",
        "rating": Decimal("4.86"),
        "total_rides": 635,
        "current_lat": 12.9688,
        "current_lng": 77.6024,
    },
    {
        "full_name": "Arjun Nair",
        "phone": "9845033445",
        "vehicle_type": "GoCar",
        "vehicle_model": "Maruti Swift Dzire",
        "vehicle_number": "KA-05-MC-9034",
        "rating": Decimal("4.95"),
        "total_rides": 289,
        "current_lat": 12.9791,
        "current_lng": 77.5912,
    },
    {
        "full_name": "Vikram Singh",
        "phone": "9845044556",
        "vehicle_type": "GoParcel",
        "vehicle_model": "TVS Jupiter Courier",
        "vehicle_number": "KA-02-PR-3108",
        "rating": Decimal("4.89"),
        "total_rides": 520,
        "current_lat": 12.9702,
        "current_lng": 77.6101,
    },
]

DEFAULT_COUPONS = [
    {
        "code": "GOFIRST",
        "title": "50% Off First Ride",
        "description": "Get 50% off up to ₹40 on any GoBike, GoAuto, or GoCar ride.",
        "discount_type": "percent",
        "discount_value": Decimal("50.00"),
        "max_discount": Decimal("40.00"),
        "min_fare": Decimal("30.00"),
        "applicable_tier": "all",
    },
    {
        "code": "BIKE20",
        "title": "Flat ₹20 Off GoBike",
        "description": "Instant ₹20 discount on GoBike rides above ₹35.",
        "discount_type": "flat",
        "discount_value": Decimal("20.00"),
        "max_discount": Decimal("20.00"),
        "min_fare": Decimal("35.00"),
        "applicable_tier": "GoBike",
    },
    {
        "code": "PARCEL25",
        "title": "25% Off Parcel Delivery",
        "description": "Save 25% up to ₹45 on city-wide GoParcel deliveries.",
        "discount_type": "percent",
        "discount_value": Decimal("25.00"),
        "max_discount": Decimal("45.00"),
        "min_fare": Decimal("35.00"),
        "applicable_tier": "GoParcel",
    },
    {
        "code": "FLOW50",
        "title": "₹50 Off GoCar Rides",
        "description": "Flat ₹50 off comfortable AC GoCar rides above ₹120.",
        "discount_type": "flat",
        "discount_value": Decimal("50.00"),
        "max_discount": Decimal("50.00"),
        "min_fare": Decimal("120.00"),
        "applicable_tier": "GoCar",
    },
]


def ensure_seed_data():
    """Ensure default Captains and promo Coupons exist in the database."""
    if not Captain.objects.exists():
        Captain.objects.bulk_create([Captain(**c) for c in DEFAULT_CAPTAINS])

    if not Coupon.objects.exists():
        Coupon.objects.bulk_create([Coupon(**c) for c in DEFAULT_COUPONS])


def normalize_ride_type(raw_type: str) -> str:
    """Normalize form/card tier keys ('bike', 'GoBike', etc.) to canonical tier names."""
    mapping = {
        "bike": "GoBike",
        "gobike": "GoBike",
        "auto": "GoAuto",
        "goauto": "GoAuto",
        "car": "GoCar",
        "gocar": "GoCar",
        "parcel": "GoParcel",
        "goparcel": "GoParcel",
    }
    cleaned = (raw_type or "").strip().lower()
    return mapping.get(cleaned, raw_type.strip() if raw_type else "GoBike")


def estimate_distance_km(
    pickup_text: str,
    dest_text: str,
    pickup_lat=None,
    pickup_lng=None,
    dest_lat=None,
    dest_lng=None,
) -> Decimal:
    """Compute road-adjusted distance in km from coordinates or deterministic text hash."""
    if all(v is not None for v in (pickup_lat, pickup_lng, dest_lat, dest_lng)):
        try:
            lat1, lon1 = math.radians(float(pickup_lat)), math.radians(float(pickup_lng))
            lat2, lon2 = math.radians(float(dest_lat)), math.radians(float(dest_lng))
            dlat = lat2 - lat1
            dlon = lon2 - lon1
            a = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
            c = 2 * math.asin(math.sqrt(a))
            straight_km = 6371.0 * c
            road_km = max(1.2, straight_km * 1.28)
            return Decimal(str(round(road_km, 2)))
        except (TypeError, ValueError):
            pass

    # Deterministic realistic urban distance (2.2 km to 14.5 km) when user enters free-text addresses
    seed_str = f"{(pickup_text or '').strip().lower()}->{(dest_text or '').strip().lower()}"
    digest = hashlib.sha256(seed_str.encode("utf-8")).hexdigest()
    num = int(digest[:6], 16)
    km = 2.2 + (num % 123) / 10.0
    return Decimal(str(round(km, 2)))


def get_active_pass(user, ride_type: str):
    """Return the user's highest-value active pass applicable to ride_type, if any."""
    if not user or not user.is_authenticated:
        return None
    now = timezone.now()
    passes = (
        UserPass.objects.filter(
            user=user,
            is_active=True,
            rides_remaining__gt=0,
            expires_at__gt=now,
        )
        .order_by("-discount_percent")
    )
    for p in passes:
        if p.applicable_tier == "all" or p.applicable_tier == ride_type:
            return p
    return None


def evaluate_coupon(code: str, ride_type: str, gross_fare: Decimal):
    """Validate a coupon code and return (coupon_obj_or_None, discount_decimal, message)."""
    ensure_seed_data()
    cleaned = (code or "").strip().upper()
    if not cleaned:
        return None, Decimal("0.00"), ""

    coupon = Coupon.objects.filter(code__iexact=cleaned, is_active=True).first()
    if not coupon:
        return None, Decimal("0.00"), f"Promo code '{cleaned}' is invalid or expired."

    if coupon.applicable_tier != "all" and coupon.applicable_tier.lower() != ride_type.lower():
        return None, Decimal("0.00"), f"'{coupon.code}' is only valid on {coupon.applicable_tier}."

    if gross_fare < coupon.min_fare:
        return None, Decimal("0.00"), f"Minimum fare of ₹{coupon.min_fare} required for '{coupon.code}'."

    if coupon.discount_type == "percent":
        discount = (gross_fare * coupon.discount_value / Decimal("100")).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        discount = min(discount, coupon.max_discount)
    else:
        discount = min(coupon.discount_value, gross_fare)

    return coupon, discount, f"'{coupon.code}' applied! You saved ₹{discount}."


def calculate_fare_breakdown(
    ride_type: str,
    distance_km: Decimal,
    user=None,
    promo_code: str = "",
    package_weight_kg: Decimal | None = None,
):
    """Return complete transparent fare breakdown dictionary for a tier."""
    canonical_type = normalize_ride_type(ride_type)
    cfg = TIER_CONFIG.get(canonical_type, TIER_CONFIG["GoBike"])

    base_fare = cfg["base_fare"]
    distance_fare = (distance_km * cfg["per_km"]).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    # Extra weight surcharge for heavier parcels (> 3kg)
    if canonical_type == "GoParcel" and package_weight_kg and package_weight_kg > Decimal("3"):
        extra_kg = package_weight_kg - Decimal("3")
        distance_fare += (extra_kg * Decimal("6.00")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    surge_multiplier = Decimal("1.00")
    gross_fare = max(cfg["min_fare"], (base_fare + distance_fare) * surge_multiplier).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )

    pass_discount = Decimal("0.00")
    active_pass = get_active_pass(user, canonical_type)
    if active_pass:
        pass_discount = (gross_fare * Decimal(active_pass.discount_percent) / Decimal("100")).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )

    coupon, coupon_discount, coupon_message = evaluate_coupon(
        promo_code, canonical_type, max(Decimal("0.00"), gross_fare - pass_discount)
    )

    total_discount = min(gross_fare, pass_discount + coupon_discount).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    total_fare = max(Decimal("10.00"), gross_fare - total_discount).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )

    duration_min = max(5, int(round(float(distance_km) / cfg["speed_kmh"] * 60)) + 2)

    return {
        "ride_type": canonical_type,
        "service_category": cfg["service_category"],
        "distance_km": distance_km,
        "estimated_duration_min": duration_min,
        "eta_min": cfg["eta_min"],
        "base_fare": base_fare,
        "distance_fare": distance_fare,
        "surge_multiplier": surge_multiplier,
        "gross_fare": gross_fare,
        "pass_discount": pass_discount,
        "coupon_discount": coupon_discount,
        "discount_amount": total_discount,
        "total_fare": total_fare,
        "active_pass_name": active_pass.plan_name if active_pass else "",
        "coupon_valid": coupon is not None,
        "coupon_message": coupon_message,
    }


def match_captain_for_ride(ride_type: str):
    """Find an available online Captain matching the requested vehicle tier."""
    ensure_seed_data()
    canonical = normalize_ride_type(ride_type)
    captain = Captain.objects.filter(vehicle_type=canonical, is_online=True).order_by("-rating").first()
    if not captain:
        captain = Captain.objects.filter(is_online=True).order_by("-rating").first()
    return captain


def record_wallet_transaction(user, amount: Decimal, tx_type: str, category: str, description: str, ride=None):
    """Atomically update UserProfile.wallet_balance and log a WalletTransaction."""
    with transaction.atomic():
        profile, _ = UserProfile.objects.select_for_update().get_or_create(user=user)
        amount = Decimal(str(amount)).quantize(Decimal("0.01"))
        if tx_type == "debit":
            if profile.wallet_balance < amount:
                raise ValueError("Insufficient GoFlow Wallet balance.")
            profile.wallet_balance -= amount
        else:
            profile.wallet_balance += amount
        profile.save()

        tx = WalletTransaction.objects.create(
            user=user,
            ride=ride,
            amount=amount,
            tx_type=tx_type,
            category=category,
            description=description,
        )
        return profile, tx


def award_completion_rewards(ride):
    """Grant GoCoins and update Captain stats when a ride completes."""
    if ride.user:
        profile, _ = UserProfile.objects.get_or_create(user=ride.user)
        coins = max(5, int(ride.total_fare // Decimal("10")))
        active_pass = get_active_pass(ride.user, ride.ride_type)
        if active_pass:
            if active_pass.plan_code == "ALL_ACCESS_30":
                coins *= 2
            if active_pass.rides_remaining > 0:
                active_pass.rides_remaining -= 1
                active_pass.save(update_fields=["rides_remaining"])
        profile.go_coins += coins
        profile.save(update_fields=["go_coins"])

    if ride.captain:
        captain = ride.captain
        captain.total_rides += 1
        captain.total_earnings += (ride.total_fare + ride.tip_amount)
        captain.save(update_fields=["total_rides", "total_earnings"])


def purchase_user_pass(user, plan_code: str):
    """Purchase a GoFlow Power Pass using GoFlow Wallet."""
    plan = PASS_PLANS.get(plan_code)
    if not plan:
        raise ValueError("Selected Power Pass plan does not exist.")

    with transaction.atomic():
        record_wallet_transaction(
            user=user,
            amount=plan["price"],
            tx_type="debit",
            category="pass_purchase",
            description=f"Purchased {plan['name']}",
        )
        # Deactivate older pass of the same tier
        UserPass.objects.filter(
            user=user, applicable_tier=plan["applicable_tier"], is_active=True
        ).update(is_active=False)

        user_pass = UserPass.objects.create(
            user=user,
            plan_code=plan["code"],
            plan_name=plan["name"],
            price=plan["price"],
            discount_percent=plan["discount_percent"],
            applicable_tier=plan["applicable_tier"],
            rides_remaining=plan["rides"],
            expires_at=timezone.now() + timedelta(days=plan["days"]),
            is_active=True,
        )
        return user_pass
