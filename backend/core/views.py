from datetime import datetime
from decimal import Decimal, InvalidOperation
import json

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_POST
from PIL import Image, UnidentifiedImageError
from rest_framework.decorators import api_view
from rest_framework.response import Response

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
    generate_otp_pin,
)
from .services import (
    CITY_LANDMARKS,
    PASS_PLANS,
    TIER_CONFIG,
    award_completion_rewards,
    calculate_fare_breakdown,
    ensure_seed_data,
    estimate_distance_km,
    evaluate_coupon,
    match_captain_for_ride,
    normalize_ride_type,
    purchase_user_pass,
    record_wallet_transaction,
)


def _parse_float(value):
    try:
        return float(value) if value not in (None, "") else None
    except (TypeError, ValueError):
        return None


def _parse_decimal(value):
    try:
        return Decimal(str(value)) if value not in (None, "") else None
    except (InvalidOperation, TypeError, ValueError):
        return None


def _serialize_ride_status(ride):
    captain_data = None
    if ride.captain:
        captain_data = {
            "id": ride.captain.id,
            "name": ride.captain.full_name,
            "phone": ride.captain.phone,
            "vehicle_type": ride.captain.vehicle_type,
            "vehicle_model": ride.captain.vehicle_model,
            "vehicle_number": ride.captain.vehicle_number,
            "rating": float(ride.captain.rating),
            "total_rides": ride.captain.total_rides,
            "lat": ride.captain.current_lat,
            "lng": ride.captain.current_lng,
        }
    return {
        "id": ride.id,
        "status": ride.status,
        "ride_type": ride.ride_type,
        "service_category": ride.service_category,
        "pickup_location": ride.pickup_location,
        "destination": ride.destination,
        "pickup_lat": ride.pickup_lat,
        "pickup_lng": ride.pickup_lng,
        "dest_lat": ride.dest_lat,
        "dest_lng": ride.dest_lng,
        "distance_km": float(ride.distance_km),
        "estimated_duration_min": ride.estimated_duration_min,
        "total_fare": float(ride.total_fare),
        "discount_amount": float(ride.discount_amount),
        "tip_amount": float(ride.tip_amount),
        "payment_method": ride.payment_method,
        "payment_status": ride.payment_status,
        "otp_pin": ride.otp_pin,
        "rating": ride.rating,
        "captain": captain_data,
    }


def website_home(request):
    ensure_seed_data()
    coupons = Coupon.objects.filter(is_active=True)[:4]
    return render(
        request,
        "core/index.html",
        {
            "landmarks": CITY_LANDMARKS,
            "coupons": coupons,
            "tiers": TIER_CONFIG,
        },
    )


@api_view(["GET"])
def home(_request):
    return Response(
        {
            "project": "GoFlow",
            "domain": "Real-Time Mobility & Delivery Platform",
            "status": "Backend is running",
            "message": "Welcome to GoFlow API",
        }
    )


@login_required
def rides(request):
    ensure_seed_data()
    status_filter = request.GET.get("status", "all").strip().lower()
    category_filter = request.GET.get("category", "all").strip().lower()
    search_query = request.GET.get("q", "").strip()

    all_user_rides = Ride.objects.filter(user=request.user).select_related("captain").order_by("-id")

    # Accurate aggregate counts across all user rides
    total_count = all_user_rides.count()
    active_count = all_user_rides.filter(
        status__in=["Requested", "Confirmed", "Arrived", "In Progress", "Upcoming"]
    ).count()
    completed_count = all_user_rides.filter(status="Completed").count()
    cancelled_count = all_user_rides.filter(status="Cancelled").count()
    parcel_count = all_user_rides.filter(service_category="parcel").count()

    filtered = all_user_rides
    if status_filter == "active":
        filtered = filtered.filter(status__in=["Requested", "Confirmed", "Arrived", "In Progress", "Upcoming"])
    elif status_filter in ("requested", "confirmed", "arrived", "in progress", "completed", "cancelled"):
        filtered = filtered.filter(status__iexact=status_filter)

    if category_filter in ("ride", "parcel"):
        filtered = filtered.filter(service_category=category_filter)

    if search_query:
        from django.db.models import Q

        filtered = filtered.filter(
            Q(pickup_location__icontains=search_query)
            | Q(destination__icontains=search_query)
            | Q(ride_type__icontains=search_query)
            | Q(customer_name__icontains=search_query)
        )

    paginator = Paginator(filtered, 6)
    page_number = request.GET.get("page")
    rides_page = paginator.get_page(page_number)

    return render(
        request,
        "core/rides.html",
        {
            "rides": rides_page,
            "stats": {
                "total": total_count,
                "active": active_count,
                "completed": completed_count,
                "cancelled": cancelled_count,
                "parcels": parcel_count,
            },
            "status_filter": status_filter,
            "category_filter": category_filter,
            "search_query": search_query,
        },
    )


@login_required
@ensure_csrf_cookie
def create_ride(request):
    ensure_seed_data()
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    saved_places = SavedPlace.objects.filter(user=request.user)
    active_coupons = Coupon.objects.filter(is_active=True)
    active_passes = [
        p for p in UserPass.objects.filter(user=request.user, is_active=True) if p.is_valid
    ]

    prefill_pickup = request.GET.get("pickup", "").strip()
    prefill_dest = request.GET.get("destination", "").strip()
    prefill_mode = request.GET.get("mode", "ride").strip().lower()
    if prefill_mode not in ("ride", "parcel"):
        prefill_mode = "ride"

    return render(
        request,
        "core/ride-booking.html",
        {
            "profile": profile,
            "saved_places": saved_places,
            "coupons": active_coupons,
            "active_passes": active_passes,
            "landmarks_json": json.dumps(CITY_LANDMARKS),
            "prefill_pickup": prefill_pickup,
            "prefill_dest": prefill_dest,
            "prefill_mode": prefill_mode,
        },
    )


@login_required
@require_GET
def estimate_fare_api(request):
    ensure_seed_data()
    pickup = request.GET.get("pickup", "").strip()
    destination = request.GET.get("destination", "").strip()
    pickup_lat = _parse_float(request.GET.get("pickup_lat"))
    pickup_lng = _parse_float(request.GET.get("pickup_lng"))
    dest_lat = _parse_float(request.GET.get("dest_lat"))
    dest_lng = _parse_float(request.GET.get("dest_lng"))
    promo_code = request.GET.get("promo_code", "").strip()
    weight_kg = _parse_decimal(request.GET.get("package_weight_kg"))

    if not pickup or not destination:
        return JsonResponse({"success": False, "message": "Pickup and destination are required."}, status=400)

    distance_km = estimate_distance_km(pickup, destination, pickup_lat, pickup_lng, dest_lat, dest_lng)
    tiers_data = {}
    for tier_name in TIER_CONFIG:
        breakdown = calculate_fare_breakdown(
            tier_name,
            distance_km,
            user=request.user,
            promo_code=promo_code,
            package_weight_kg=weight_kg,
        )
        tiers_data[TIER_CONFIG[tier_name]["key"]] = {
            "ride_type": breakdown["ride_type"],
            "service_category": breakdown["service_category"],
            "distance_km": float(breakdown["distance_km"]),
            "eta_min": breakdown["eta_min"],
            "estimated_duration_min": breakdown["estimated_duration_min"],
            "base_fare": float(breakdown["base_fare"]),
            "distance_fare": float(breakdown["distance_fare"]),
            "gross_fare": float(breakdown["gross_fare"]),
            "pass_discount": float(breakdown["pass_discount"]),
            "coupon_discount": float(breakdown["coupon_discount"]),
            "discount_amount": float(breakdown["discount_amount"]),
            "total_fare": float(breakdown["total_fare"]),
            "active_pass_name": breakdown["active_pass_name"],
            "coupon_valid": breakdown["coupon_valid"],
            "coupon_message": breakdown["coupon_message"],
        }

    return JsonResponse(
        {
            "success": True,
            "distance_km": float(distance_km),
            "tiers": tiers_data,
        }
    )


@login_required
@require_POST
def validate_coupon_api(request):
    ensure_seed_data()
    code = request.POST.get("code", "").strip()
    ride_type = normalize_ride_type(request.POST.get("ride_type", "GoBike"))
    gross_fare = _parse_decimal(request.POST.get("gross_fare")) or Decimal("60.00")

    coupon, discount, message = evaluate_coupon(code, ride_type, gross_fare)
    return JsonResponse(
        {
            "success": coupon is not None,
            "code": coupon.code if coupon else "",
            "discount": float(discount),
            "message": message,
        },
        status=200 if coupon else 400,
    )


@login_required
@require_POST
@ensure_csrf_cookie
def create_ride_api(request):
    ensure_seed_data()
    customer_name = request.POST.get("customer_name", "").strip()
    phone = request.POST.get("phone", "").strip()
    pickup_location = request.POST.get("pickup_location", "").strip()
    destination = request.POST.get("destination", "").strip()
    ride_type = normalize_ride_type(request.POST.get("ride_type", ""))

    if not all([customer_name, phone, pickup_location, destination, ride_type]):
        return JsonResponse(
            {"success": False, "message": "Please complete all required fields."},
            status=400,
        )

    if not phone.isdigit() or len(phone) != 10:
        return JsonResponse(
            {"success": False, "message": "Enter a valid 10-digit phone number."},
            status=400,
        )

    if pickup_location.casefold() == destination.casefold():
        return JsonResponse(
            {"success": False, "message": "Pickup and destination must be different."},
            status=400,
        )

    service_category = request.POST.get("service_category", "").strip().lower()
    if service_category not in ("ride", "parcel"):
        service_category = "parcel" if ride_type == "GoParcel" else "ride"

    pickup_lat = _parse_float(request.POST.get("pickup_lat")) or 12.9716
    pickup_lng = _parse_float(request.POST.get("pickup_lng")) or 77.5946
    dest_lat = _parse_float(request.POST.get("dest_lat")) or 12.9352
    dest_lng = _parse_float(request.POST.get("dest_lng")) or 77.6245

    promo_code = request.POST.get("promo_code", "").strip().upper()
    payment_method = request.POST.get("payment_method", "cash").strip().lower()
    if payment_method not in ("cash", "wallet", "upi", "card"):
        payment_method = "cash"

    receiver_name = request.POST.get("receiver_name", "").strip()
    receiver_phone = request.POST.get("receiver_phone", "").strip()
    package_type = request.POST.get("package_type", "").strip()
    package_weight_kg = _parse_decimal(request.POST.get("package_weight_kg"))
    delivery_notes = request.POST.get("delivery_notes", "").strip()

    if service_category == "parcel":
        if not receiver_name or not receiver_phone or not receiver_phone.isdigit() or len(receiver_phone) != 10:
            return JsonResponse(
                {
                    "success": False,
                    "message": "Parcel deliveries require valid receiver name and 10-digit phone number.",
                },
                status=400,
            )

    scheduled_raw = request.POST.get("scheduled_for", "").strip()
    scheduled_for = None
    if scheduled_raw:
        parsed_dt = parse_datetime(scheduled_raw)
        if parsed_dt is None:
            try:
                parsed_dt = datetime.fromisoformat(scheduled_raw)
            except ValueError:
                parsed_dt = None
        if parsed_dt is not None:
            if timezone.is_naive(parsed_dt):
                parsed_dt = timezone.make_aware(parsed_dt)
            scheduled_for = parsed_dt

    distance_km = estimate_distance_km(
        pickup_location, destination, pickup_lat, pickup_lng, dest_lat, dest_lng
    )
    fare = calculate_fare_breakdown(
        ride_type,
        distance_km,
        user=request.user,
        promo_code=promo_code,
        package_weight_kg=package_weight_kg,
    )

    auto_match = request.POST.get("auto_match", "true").lower() != "false"
    captain = match_captain_for_ride(ride_type) if (auto_match and not scheduled_for) else None
    initial_status = "Confirmed" if captain else "Requested"
    payment_status = "pending"

    try:
        with transaction.atomic():
            ride = Ride.objects.create(
                user=request.user,
                captain=captain,
                customer_name=customer_name,
                phone=phone,
                pickup_location=pickup_location,
                destination=destination,
                ride_type=ride_type,
                status=initial_status,
                service_category=service_category,
                pickup_lat=pickup_lat,
                pickup_lng=pickup_lng,
                dest_lat=dest_lat,
                dest_lng=dest_lng,
                distance_km=fare["distance_km"],
                estimated_duration_min=fare["estimated_duration_min"],
                base_fare=fare["base_fare"],
                distance_fare=fare["distance_fare"],
                surge_multiplier=fare["surge_multiplier"],
                discount_amount=fare["discount_amount"],
                total_fare=fare["total_fare"],
                payment_method=payment_method,
                payment_status=payment_status,
                promo_code=promo_code if fare["coupon_valid"] else "",
                otp_pin=generate_otp_pin(),
                scheduled_for=scheduled_for,
                receiver_name=receiver_name,
                receiver_phone=receiver_phone,
                package_type=package_type,
                package_weight_kg=package_weight_kg,
                delivery_notes=delivery_notes,
            )

            if payment_method == "wallet":
                record_wallet_transaction(
                    user=request.user,
                    amount=fare["total_fare"],
                    tx_type="debit",
                    category="ride_payment",
                    description=f"Payment for {ride_type} (#{ride.pk})",
                    ride=ride,
                )
                ride.payment_status = "paid"
                ride.save(update_fields=["payment_status"])
    except ValueError as exc:
        return JsonResponse({"success": False, "message": str(exc)}, status=400)

    return JsonResponse(
        {
            "success": True,
            "message": "Your ride has been booked successfully!",
            "ride_id": ride.pk,
            "otp_pin": ride.otp_pin,
            "total_fare": float(ride.total_fare),
            "status": ride.status,
            "track_url": f"/rides/{ride.pk}/track/",
        }
    )


@login_required
@ensure_csrf_cookie
def track_ride(request, ride_id):
    ride = get_object_or_404(Ride.objects.select_related("captain"), pk=ride_id, user=request.user)
    emergency_contacts = EmergencyContact.objects.filter(user=request.user)
    return render(
        request,
        "core/track_ride.html",
        {
            "ride": ride,
            "emergency_contacts": emergency_contacts,
            "ride_json": json.dumps(_serialize_ride_status(ride)),
        },
    )


@login_required
def ride_receipt(request, ride_id):
    ride = get_object_or_404(Ride.objects.select_related("captain"), pk=ride_id, user=request.user)
    return render(request, "core/ride_receipt.html", {"ride": ride})


@login_required
@require_GET
def ride_status_api(request, ride_id):
    ride = get_object_or_404(Ride.objects.select_related("captain"), pk=ride_id, user=request.user)
    return JsonResponse({"success": True, "ride": _serialize_ride_status(ride)})


@login_required
@require_POST
def advance_ride_api(request, ride_id):
    """Advance ride lifecycle cleanly for live rider tracking or OTP verification."""
    ride = get_object_or_404(Ride.objects.select_related("captain"), pk=ride_id, user=request.user)
    target_status = request.POST.get("target_status", "").strip()
    otp_input = request.POST.get("otp_pin", "").strip()

    if ride.status == "Cancelled":
        return JsonResponse({"success": False, "message": "Cancelled rides cannot be updated."}, status=400)

    transitions = {
        "Requested": "Confirmed",
        "Confirmed": "Arrived",
        "Arrived": "In Progress",
        "In Progress": "Completed",
    }

    next_status = target_status or transitions.get(ride.status)
    if not next_status:
        return JsonResponse({"success": True, "ride": _serialize_ride_status(ride)})

    if next_status == "Confirmed" and not ride.captain:
        ride.captain = match_captain_for_ride(ride.ride_type)

    if next_status == "In Progress":
        if otp_input and otp_input != ride.otp_pin:
            return JsonResponse({"success": False, "message": "Invalid 4-digit OTP PIN."}, status=400)
        ride.started_at = timezone.now()

    if next_status == "Completed":
        ride.completed_at = timezone.now()
        if ride.payment_status == "pending":
            ride.payment_status = "paid"
        award_completion_rewards(ride)

    ride.status = next_status
    ride.save()
    return JsonResponse({"success": True, "ride": _serialize_ride_status(ride)})


@login_required
@require_POST
def cancel_ride_api(request, ride_id):
    ride = get_object_or_404(Ride, pk=ride_id, user=request.user)
    if ride.status in ("Completed", "Cancelled"):
        return JsonResponse({"success": False, "message": f"Ride is already {ride.status}."}, status=400)

    reason = request.POST.get("reason", "Cancelled by rider").strip()[:200]
    with transaction.atomic():
        ride.status = "Cancelled"
        ride.cancellation_reason = reason
        if ride.payment_method == "wallet" and ride.payment_status == "paid":
            record_wallet_transaction(
                user=request.user,
                amount=ride.total_fare,
                tx_type="credit",
                category="refund",
                description=f"Refund for cancelled ride #{ride.pk}",
                ride=ride,
            )
            ride.payment_status = "refunded"
        ride.save()

    return JsonResponse(
        {
            "success": True,
            "message": "Ride cancelled successfully."
            + (" Wallet refund processed." if ride.payment_status == "refunded" else ""),
            "ride": _serialize_ride_status(ride),
        }
    )


@login_required
@require_POST
def rate_ride_api(request, ride_id):
    ride = get_object_or_404(Ride.objects.select_related("captain"), pk=ride_id, user=request.user)
    if ride.status != "Completed":
        return JsonResponse({"success": False, "message": "Only completed rides can be rated."}, status=400)

    try:
        rating_val = int(request.POST.get("rating", 0))
    except (TypeError, ValueError):
        rating_val = 0

    if rating_val < 1 or rating_val > 5:
        return JsonResponse({"success": False, "message": "Select a rating between 1 and 5 stars."}, status=400)

    tip_val = _parse_decimal(request.POST.get("tip_amount")) or Decimal("0.00")
    if tip_val < Decimal("0.00"):
        tip_val = Decimal("0.00")

    review_tags = request.POST.get("review_tags", "").strip()[:255]
    review_comment = request.POST.get("review_comment", "").strip()

    try:
        with transaction.atomic():
            if tip_val > Decimal("0.00") and ride.tip_amount == Decimal("0.00"):
                if ride.payment_method == "wallet":
                    record_wallet_transaction(
                        user=request.user,
                        amount=tip_val,
                        tx_type="debit",
                        category="ride_payment",
                        description=f"Captain tip for ride #{ride.pk}",
                        ride=ride,
                    )
                ride.tip_amount = tip_val
                if ride.captain:
                    ride.captain.total_earnings += tip_val
                    ride.captain.save(update_fields=["total_earnings"])

            ride.rating = rating_val
            ride.review_tags = review_tags
            ride.review_comment = review_comment
            ride.save()

            if ride.captain:
                # Smooth rolling update for Captain rating
                c = ride.captain
                new_avg = ((c.rating * Decimal("9")) + Decimal(rating_val)) / Decimal("10")
                c.rating = min(Decimal("5.00"), new_avg.quantize(Decimal("0.01")))
                c.save(update_fields=["rating"])
    except ValueError as exc:
        return JsonResponse({"success": False, "message": str(exc)}, status=400)

    return JsonResponse(
        {
            "success": True,
            "message": "Thank you for rating your GoFlow Captain!",
            "rating": ride.rating,
            "tip_amount": float(ride.tip_amount),
        }
    )


@login_required
@require_POST
def trigger_sos_api(request, ride_id):
    ride = get_object_or_404(Ride, pk=ride_id, user=request.user)
    note = request.POST.get("note", "Emergency SOS triggered from live ride tracker").strip()[:250]
    location_text = request.POST.get("location_text", ride.pickup_location).strip()[:200]

    alert = SafetyAlert.objects.create(
        user=request.user,
        ride=ride,
        location_text=location_text,
        note=note,
        status="Active",
    )
    contacts = list(
        EmergencyContact.objects.filter(user=request.user).values("name", "phone", "relation")
    )
    return JsonResponse(
        {
            "success": True,
            "alert_id": alert.id,
            "message": "SOS alert activated! GoFlow 24x7 Safety Desk and your trusted contacts have been notified.",
            "contacts_notified": contacts,
        }
    )


@login_required
def update_ride(request, ride_id):
    ride = get_object_or_404(Ride, pk=ride_id, user=request.user)

    if request.method == "POST":
        customer_name = request.POST.get("customer_name", "").strip()
        phone = request.POST.get("phone", "").strip()
        pickup_location = request.POST.get("pickup_location", "").strip()
        destination = request.POST.get("destination", "").strip()
        ride_type = normalize_ride_type(request.POST.get("ride_type", "").strip())
        status = request.POST.get("status", "").strip()

        if not all([customer_name, phone, pickup_location, destination, ride_type, status]):
            return render(
                request,
                "core/edit_ride.html",
                {"ride": ride, "error": "Please complete all fields."},
            )

        if not phone.isdigit() or len(phone) != 10:
            return render(
                request,
                "core/edit_ride.html",
                {"ride": ride, "error": "Enter a valid 10-digit phone number."},
            )

        if pickup_location.casefold() == destination.casefold():
            return render(
                request,
                "core/edit_ride.html",
                {"ride": ride, "error": "Pickup and destination must be different."},
            )

        ride.customer_name = customer_name
        ride.phone = phone
        ride.pickup_location = pickup_location
        ride.destination = destination
        ride.ride_type = ride_type
        ride.service_category = "parcel" if ride_type == "GoParcel" else "ride"
        ride.status = status
        ride.save()

        return redirect("rides")

    return render(request, "core/edit_ride.html", {"ride": ride})


@login_required
@require_POST
def delete_ride(request, ride_id):
    ride = get_object_or_404(Ride, pk=ride_id, user=request.user)
    ride.delete()
    return redirect("rides")


def signup(request):
    if request.method == "POST":
        form = UserCreationForm(request.POST)
        if form.is_valid():
            try:
                with transaction.atomic():
                    user = form.save()
                    profile, created = UserProfile.objects.get_or_create(user=user)
                    if created:
                        WalletTransaction.objects.create(
                            user=user,
                            amount=Decimal("250.00"),
                            tx_type="credit",
                            category="coin_reward",
                            description="Welcome bonus credited to GoFlow Wallet",
                        )
                login(request, user)
                return redirect("home")
            except IntegrityError:
                form.add_error(
                    "username",
                    "This username is already taken. Please choose another.",
                )
    else:
        form = UserCreationForm()

    return render(request, "core/signup.html", {"form": form})


@login_required
def profile(request):
    user_profile, _ = UserProfile.objects.get_or_create(user=request.user)
    saved_places = SavedPlace.objects.filter(user=request.user)
    emergency_contacts = EmergencyContact.objects.filter(user=request.user)

    if request.method == "POST":
        if "update_info" in request.POST:
            full_name = request.POST.get("full_name", "").strip()[:120]
            phone = request.POST.get("phone", "").strip()
            email = request.POST.get("email", "").strip()
            preferred_payment = request.POST.get("preferred_payment", "cash").strip()

            if phone and (not phone.isdigit() or len(phone) != 10):
                messages.error(request, "Please enter a valid 10-digit phone number.")
                return redirect("profile")

            user_profile.full_name = full_name
            user_profile.phone = phone
            if preferred_payment in ("cash", "wallet", "upi", "card"):
                user_profile.preferred_payment = preferred_payment
            user_profile.save()

            if email != request.user.email:
                request.user.email = email
                request.user.save(update_fields=["email"])

            messages.success(request, "Personal details updated successfully!")
            return redirect("profile")

        if "remove_image" in request.POST:
            if (
                user_profile.profile_image
                and user_profile.profile_image.name != "profile_images/default.png"
            ):
                user_profile.profile_image.delete(save=False)
            user_profile.profile_image = None
            user_profile.save()
            messages.success(request, "Your profile picture has been removed successfully!")
            return redirect("profile")

        uploaded_image = request.FILES.get("profile_image")
        if uploaded_image:
            error = validate_profile_image(uploaded_image)
            if error:
                messages.error(request, error)
            else:
                if (
                    user_profile.profile_image
                    and user_profile.profile_image.name != "profile_images/default.png"
                ):
                    user_profile.profile_image.delete(save=False)
                user_profile.profile_image = uploaded_image
                user_profile.save()
                messages.success(request, "Your profile picture has been updated successfully!")
        else:
            messages.error(request, "Please select an image to upload.")
        return redirect("profile")

    return render(
        request,
        "core/profile.html",
        {
            "profile": user_profile,
            "saved_places": saved_places,
            "emergency_contacts": emergency_contacts,
        },
    )


@login_required
@require_POST
def saved_places_api(request):
    label = request.POST.get("label", "").strip()[:40]
    address = request.POST.get("address", "").strip()[:200]
    lat = _parse_float(request.POST.get("lat")) or 12.9716
    lng = _parse_float(request.POST.get("lng")) or 77.5946

    if not label or not address:
        return JsonResponse({"success": False, "message": "Label and address are required."}, status=400)

    place = SavedPlace.objects.create(
        user=request.user,
        label=label,
        address=address,
        lat=lat,
        lng=lng,
    )
    if request.headers.get("X-Requested-With") == "XMLHttpRequest" or "application/json" in request.headers.get("Accept", ""):
        return JsonResponse(
            {
                "success": True,
                "place": {"id": place.id, "label": place.label, "address": place.address, "lat": place.lat, "lng": place.lng},
            }
        )
    messages.success(request, f"Saved place '{place.label}' added!")
    return redirect("profile")


@login_required
@require_POST
def delete_saved_place_api(request, place_id):
    place = get_object_or_404(SavedPlace, pk=place_id, user=request.user)
    place.delete()
    if request.headers.get("X-Requested-With") == "XMLHttpRequest" or "application/json" in request.headers.get("Accept", ""):
        return JsonResponse({"success": True})
    messages.success(request, "Saved place removed.")
    return redirect("profile")


@login_required
@ensure_csrf_cookie
def wallet_dashboard(request):
    ensure_seed_data()
    user_profile, _ = UserProfile.objects.get_or_create(user=request.user)
    transactions = WalletTransaction.objects.filter(user=request.user)[:20]
    coupons = Coupon.objects.filter(is_active=True)
    active_passes = [p for p in UserPass.objects.filter(user=request.user, is_active=True) if p.is_valid]
    return render(
        request,
        "core/wallet.html",
        {
            "profile": user_profile,
            "transactions": transactions,
            "coupons": coupons,
            "pass_plans": PASS_PLANS.values(),
            "active_passes": active_passes,
        },
    )


@login_required
@require_POST
def wallet_topup_api(request):
    amount = _parse_decimal(request.POST.get("amount"))
    if not amount or amount < Decimal("10") or amount > Decimal("10000"):
        return JsonResponse(
            {"success": False, "message": "Enter an amount between ₹10 and ₹10,000."},
            status=400,
        )
    profile, tx = record_wallet_transaction(
        user=request.user,
        amount=amount,
        tx_type="credit",
        category="topup",
        description=f"Added ₹{amount} to GoFlow Wallet",
    )
    return JsonResponse(
        {
            "success": True,
            "wallet_balance": float(profile.wallet_balance),
            "message": f"₹{amount} added to your GoFlow Wallet!",
        }
    )


@login_required
@require_POST
def redeem_coins_api(request):
    with transaction.atomic():
        profile, _ = UserProfile.objects.select_for_update().get_or_create(user=request.user)
        if profile.go_coins < 50:
            return JsonResponse(
                {"success": False, "message": "You need at least 50 GoCoins to redeem."},
                status=400,
            )
        redeem_blocks = profile.go_coins // 50
        coins_used = redeem_blocks * 50
        cash_value = Decimal(redeem_blocks * 10)
        profile.go_coins -= coins_used
        profile.save(update_fields=["go_coins"])

    profile, _ = record_wallet_transaction(
        user=request.user,
        amount=cash_value,
        tx_type="credit",
        category="coin_reward",
        description=f"Redeemed {coins_used} GoCoins for ₹{cash_value}",
    )
    return JsonResponse(
        {
            "success": True,
            "wallet_balance": float(profile.wallet_balance),
            "go_coins": profile.go_coins,
            "message": f"Converted {coins_used} GoCoins into ₹{cash_value} Wallet balance!",
        }
    )


@login_required
@require_POST
def purchase_pass_api(request):
    plan_code = request.POST.get("plan_code", "").strip()
    try:
        user_pass = purchase_user_pass(request.user, plan_code)
    except ValueError as exc:
        return JsonResponse({"success": False, "message": str(exc)}, status=400)

    profile = UserProfile.objects.get(user=request.user)
    return JsonResponse(
        {
            "success": True,
            "message": f"{user_pass.plan_name} activated! Enjoy {user_pass.discount_percent}% off.",
            "wallet_balance": float(profile.wallet_balance),
        }
    )


@login_required
@ensure_csrf_cookie
def captain_portal(request):
    ensure_seed_data()
    captain = Captain.objects.filter(user=request.user).first()

    if request.method == "POST" and not captain:
        full_name = request.POST.get("full_name", "").strip()
        phone = request.POST.get("phone", "").strip()
        vehicle_type = normalize_ride_type(request.POST.get("vehicle_type", "GoBike"))
        vehicle_model = request.POST.get("vehicle_model", "").strip()
        vehicle_number = request.POST.get("vehicle_number", "").strip().upper()
        license_number = request.POST.get("license_number", "").strip().upper()

        if not all([full_name, phone, vehicle_model, vehicle_number, license_number]):
            messages.error(request, "Please fill all Captain onboarding fields.")
            return redirect("captain_portal")
        if not phone.isdigit() or len(phone) != 10:
            messages.error(request, "Enter a valid 10-digit mobile number.")
            return redirect("captain_portal")

        captain = Captain.objects.create(
            user=request.user,
            full_name=full_name,
            phone=phone,
            vehicle_type=vehicle_type,
            vehicle_model=vehicle_model,
            vehicle_number=vehicle_number,
            license_number=license_number,
            is_online=True,
            is_verified=True,
        )
        messages.success(request, "Welcome aboard, Captain! You are now online and ready for trips.")
        return redirect("captain_portal")

    open_requests = []
    my_active_trips = []
    my_completed_trips = []
    if captain:
        open_requests = Ride.objects.filter(status="Requested").order_by("-id")[:12]
        my_active_trips = Ride.objects.filter(
            captain=captain, status__in=["Confirmed", "Arrived", "In Progress"]
        ).order_by("-id")
        my_completed_trips = Ride.objects.filter(captain=captain, status="Completed").order_by("-id")[:10]

    return render(
        request,
        "core/captain.html",
        {
            "captain": captain,
            "open_requests": open_requests,
            "my_active_trips": my_active_trips,
            "my_completed_trips": my_completed_trips,
        },
    )


@login_required
@require_POST
def captain_toggle_online_api(request):
    captain = get_object_or_404(Captain, user=request.user)
    captain.is_online = not captain.is_online
    captain.save(update_fields=["is_online"])
    return JsonResponse({"success": True, "is_online": captain.is_online})


@login_required
@require_POST
def captain_ride_action_api(request, ride_id):
    captain = get_object_or_404(Captain, user=request.user)
    ride = get_object_or_404(Ride, pk=ride_id)
    action = request.POST.get("action", "").strip()

    if action == "accept":
        if ride.status != "Requested":
            return JsonResponse({"success": False, "message": "Ride is no longer available."}, status=400)
        ride.captain = captain
        ride.status = "Confirmed"
        ride.save(update_fields=["captain", "status"])
        return JsonResponse({"success": True, "message": f"Accepted Ride #{ride.id}!", "status": ride.status})

    if ride.captain_id != captain.id:
        return JsonResponse({"success": False, "message": "You are not assigned to this ride."}, status=403)

    if action == "arrive":
        ride.status = "Arrived"
        ride.save(update_fields=["status"])
        return JsonResponse({"success": True, "message": "Marked arrived at pickup.", "status": ride.status})

    if action == "start":
        otp = request.POST.get("otp_pin", "").strip()
        if otp != ride.otp_pin:
            return JsonResponse({"success": False, "message": "Incorrect 4-digit rider OTP PIN."}, status=400)
        ride.status = "In Progress"
        ride.started_at = timezone.now()
        ride.save(update_fields=["status", "started_at"])
        return JsonResponse({"success": True, "message": "OTP verified! Trip started.", "status": ride.status})

    if action == "complete":
        ride.status = "Completed"
        ride.completed_at = timezone.now()
        if ride.payment_status == "pending":
            ride.payment_status = "paid"
        ride.save()
        award_completion_rewards(ride)
        return JsonResponse({"success": True, "message": f"Trip #{ride.id} completed! Fare earned.", "status": ride.status})

    return JsonResponse({"success": False, "message": "Unknown captain action."}, status=400)


@login_required
def safety_center(request):
    if request.method == "POST":
        form_type = request.POST.get("form_type", "")
        if form_type == "contact":
            name = request.POST.get("name", "").strip()[:100]
            phone = request.POST.get("phone", "").strip()
            relation = request.POST.get("relation", "Family").strip()[:50]
            if not name or not phone.isdigit() or len(phone) != 10:
                messages.error(request, "Provide a valid contact name and 10-digit phone number.")
            else:
                EmergencyContact.objects.create(user=request.user, name=name, phone=phone, relation=relation)
                messages.success(request, f"{name} added as a trusted emergency contact.")
            return redirect("safety_center")

        if form_type == "ticket":
            category = request.POST.get("category", "Ride & Fare").strip()[:60]
            subject = request.POST.get("subject", "").strip()[:140]
            message_body = request.POST.get("message", "").strip()
            ride_id = request.POST.get("ride_id", "").strip()
            linked_ride = None
            if ride_id.isdigit():
                linked_ride = Ride.objects.filter(pk=int(ride_id), user=request.user).first()

            if not subject or not message_body:
                messages.error(request, "Subject and message are required for a support ticket.")
            else:
                SupportTicket.objects.create(
                    user=request.user,
                    ride=linked_ride,
                    category=category,
                    subject=subject,
                    message=message_body,
                )
                messages.success(request, "Support ticket submitted! Our 24x7 team will respond shortly.")
            return redirect("safety_center")

    contacts = EmergencyContact.objects.filter(user=request.user)
    alerts = SafetyAlert.objects.filter(user=request.user)[:10]
    tickets = SupportTicket.objects.filter(user=request.user)[:10]
    recent_rides = Ride.objects.filter(user=request.user).order_by("-id")[:10]

    return render(
        request,
        "core/safety.html",
        {
            "contacts": contacts,
            "alerts": alerts,
            "tickets": tickets,
            "recent_rides": recent_rides,
        },
    )


@login_required
@require_POST
def delete_emergency_contact(request, contact_id):
    contact = get_object_or_404(EmergencyContact, pk=contact_id, user=request.user)
    contact.delete()
    messages.success(request, "Emergency contact removed.")
    return redirect("safety_center")


def validate_profile_image(image):
    allowed_formats = ["JPEG", "PNG"]
    max_size = 2 * 1024 * 1024  # 2 MB

    if image.size > max_size:
        return "Image size must not exceed 2 MB."

    try:
        img = Image.open(image)
        img.verify()
        if img.format not in allowed_formats:
            return "Only JPG, JPEG and PNG images are allowed."
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
        return "Please upload a valid image file."
    finally:
        image.seek(0)

    return None
