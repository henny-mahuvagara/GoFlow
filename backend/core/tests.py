from decimal import Decimal
import json

from django.contrib.auth.models import User
from django.test import Client, TestCase
from django.urls import reverse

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


class GoFlowRapidoFeatureTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username="rider1", password="StrongPassword123!")
        self.profile = UserProfile.objects.create(
            user=self.user,
            full_name="Rider One",
            phone="9876543210",
            wallet_balance=Decimal("500.00"),
            go_coins=150,
        )
        self.client.login(username="rider1", password="StrongPassword123!")

    def test_home_and_booking_pages_render(self):
        for route in ["home", "create_ride", "rides", "wallet", "captain_portal", "safety_center", "profile"]:
            resp = self.client.get(reverse(route))
            self.assertEqual(resp.status_code, 200, f"Route {route} failed to render")

    def test_fare_estimation_and_coupon_validation(self):
        resp = self.client.get(
            reverse("estimate_fare_api"),
            {
                "pickup": "MG Road Metro Station",
                "destination": "Indiranagar 100ft Road",
                "promo_code": "GOFIRST",
            },
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertTrue(data["success"])
        self.assertIn("bike", data["tiers"])
        self.assertIn("auto", data["tiers"])
        self.assertIn("car", data["tiers"])
        self.assertIn("parcel", data["tiers"])
        self.assertTrue(data["tiers"]["bike"]["coupon_valid"])
        self.assertGreater(data["tiers"]["bike"]["discount_amount"], 0)

    def test_create_ride_with_wallet_payment_and_otp_lifecycle(self):
        resp = self.client.post(
            reverse("create_ride_api"),
            {
                "customer_name": "Rider One",
                "phone": "9876543210",
                "pickup_location": "MG Road Metro Station",
                "destination": "Koramangala 4th Block",
                "ride_type": "GoBike",
                "service_category": "ride",
                "payment_method": "wallet",
                "promo_code": "GOFIRST",
            },
        )
        self.assertEqual(resp.status_code, 200)
        payload = resp.json()
        self.assertTrue(payload["success"])
        ride = Ride.objects.get(pk=payload["ride_id"])
        self.assertEqual(ride.status, "Confirmed")
        self.assertIsNotNone(ride.captain)
        self.assertEqual(len(ride.otp_pin), 4)
        self.assertEqual(ride.payment_status, "paid")

        self.profile.refresh_from_db()
        self.assertLess(self.profile.wallet_balance, Decimal("500.00"))

        # Track page & receipt render
        self.assertEqual(self.client.get(reverse("track_ride", args=[ride.id])).status_code, 200)
        self.assertEqual(self.client.get(reverse("ride_receipt", args=[ride.id])).status_code, 200)

        # Advance: Confirmed -> Arrived -> In Progress (with OTP check) -> Completed
        self.assertEqual(
            self.client.post(reverse("advance_ride_api", args=[ride.id])).json()["ride"]["status"],
            "Arrived",
        )
        bad_otp = self.client.post(
            reverse("advance_ride_api", args=[ride.id]),
            {"target_status": "In Progress", "otp_pin": "0000" if ride.otp_pin != "0000" else "9999"},
        )
        self.assertEqual(bad_otp.status_code, 400)

        good_start = self.client.post(
            reverse("advance_ride_api", args=[ride.id]),
            {"target_status": "In Progress", "otp_pin": ride.otp_pin},
        )
        self.assertEqual(good_start.status_code, 200)
        self.assertEqual(good_start.json()["ride"]["status"], "In Progress")

        done = self.client.post(reverse("advance_ride_api", args=[ride.id]))
        self.assertEqual(done.json()["ride"]["status"], "Completed")

        # Rating + Tip
        rate_resp = self.client.post(
            reverse("rate_ride_api", args=[ride.id]),
            {
                "rating": 5,
                "tip_amount": "20",
                "review_tags": "Polite Captain, Helmet Provided",
                "review_comment": "Great ride!",
            },
        )
        self.assertEqual(rate_resp.status_code, 200)
        ride.refresh_from_db()
        self.assertEqual(ride.rating, 5)
        self.assertEqual(ride.tip_amount, Decimal("20.00"))

    def test_create_parcel_and_cancel_with_wallet_refund(self):
        # Missing receiver fails validation
        bad = self.client.post(
            reverse("create_ride_api"),
            {
                "customer_name": "Rider One",
                "phone": "9876543210",
                "pickup_location": "Indiranagar",
                "destination": "HSR Layout",
                "ride_type": "GoParcel",
                "service_category": "parcel",
            },
        )
        self.assertEqual(bad.status_code, 400)

        ok = self.client.post(
            reverse("create_ride_api"),
            {
                "customer_name": "Rider One",
                "phone": "9876543210",
                "pickup_location": "Indiranagar",
                "destination": "HSR Layout",
                "ride_type": "GoParcel",
                "service_category": "parcel",
                "payment_method": "wallet",
                "receiver_name": "Amit Shah",
                "receiver_phone": "9988776655",
                "package_type": "Documents",
                "package_weight_kg": "2.0",
            },
        )
        self.assertEqual(ok.status_code, 200)
        ride_id = ok.json()["ride_id"]

        before_cancel = UserProfile.objects.get(user=self.user).wallet_balance
        cancel_resp = self.client.post(
            reverse("cancel_ride_api", args=[ride_id]),
            {"reason": "Changed plan"},
        )
        self.assertEqual(cancel_resp.status_code, 200)
        after_cancel = UserProfile.objects.get(user=self.user).wallet_balance
        self.assertGreater(after_cancel, before_cancel)

    def test_wallet_topup_coin_redemption_and_power_pass(self):
        topup = self.client.post(reverse("wallet_topup_api"), {"amount": "200"})
        self.assertEqual(topup.status_code, 200)
        self.assertEqual(topup.json()["wallet_balance"], 700.0)

        redeem = self.client.post(reverse("redeem_coins_api"))
        self.assertEqual(redeem.status_code, 200)
        self.assertEqual(redeem.json()["go_coins"], 0)
        self.assertEqual(redeem.json()["wallet_balance"], 730.0)

        buy_pass = self.client.post(reverse("purchase_pass_api"), {"plan_code": "BIKE_PASS_30"})
        self.assertEqual(buy_pass.status_code, 200)
        self.assertTrue(UserPass.objects.filter(user=self.user, plan_code="BIKE_PASS_30", is_active=True).exists())

    def test_captain_onboarding_and_dispatch_workflow(self):
        onboard = self.client.post(
            reverse("captain_portal"),
            {
                "full_name": "Captain Rider",
                "phone": "9123456789",
                "vehicle_type": "GoBike",
                "vehicle_model": "TVS Apache",
                "vehicle_number": "KA-01-XY-7788",
                "license_number": "KA0120260001",
            },
        )
        self.assertEqual(onboard.status_code, 302)
        captain = Captain.objects.get(user=self.user)

        # Create unassigned ride (auto_match=false)
        create_resp = self.client.post(
            reverse("create_ride_api"),
            {
                "customer_name": "Passenger A",
                "phone": "9000011111",
                "pickup_location": "Whitefield",
                "destination": "MG Road",
                "ride_type": "GoBike",
                "auto_match": "false",
            },
        )
        ride_id = create_resp.json()["ride_id"]
        ride = Ride.objects.get(pk=ride_id)
        self.assertEqual(ride.status, "Requested")

        # Captain accepts -> arrives -> starts with OTP -> completes
        self.assertEqual(
            self.client.post(reverse("captain_ride_action_api", args=[ride_id]), {"action": "accept"}).status_code,
            200,
        )
        self.assertEqual(
            self.client.post(reverse("captain_ride_action_api", args=[ride_id]), {"action": "arrive"}).status_code,
            200,
        )
        self.assertEqual(
            self.client.post(
                reverse("captain_ride_action_api", args=[ride_id]),
                {"action": "start", "otp_pin": ride.otp_pin},
            ).status_code,
            200,
        )
        self.assertEqual(
            self.client.post(reverse("captain_ride_action_api", args=[ride_id]), {"action": "complete"}).status_code,
            200,
        )
        captain.refresh_from_db()
        self.assertGreater(captain.total_earnings, Decimal("0.00"))

    def test_safety_sos_saved_places_and_support_ticket(self):
        # Saved place
        sp = self.client.post(
            reverse("saved_places_api"),
            {"label": "Home", "address": "HSR Sector 2"},
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(sp.status_code, 200)
        self.assertTrue(SavedPlace.objects.filter(user=self.user, label="Home").exists())

        # Emergency contact & support ticket
        self.client.post(
            reverse("safety_center"),
            {"form_type": "contact", "name": "Mom", "phone": "9888877777", "relation": "Family"},
        )
        self.assertTrue(EmergencyContact.objects.filter(user=self.user, name="Mom").exists())

        self.client.post(
            reverse("safety_center"),
            {"form_type": "ticket", "category": "Ride & Fare", "subject": "Fare check", "message": "Need help"},
        )
        self.assertTrue(SupportTicket.objects.filter(user=self.user, subject="Fare check").exists())

        # Trigger SOS on ride
        r = Ride.objects.create(
            user=self.user,
            customer_name="Rider One",
            phone="9876543210",
            pickup_location="A",
            destination="B",
            ride_type="GoBike",
        )
        sos = self.client.post(reverse("trigger_sos_api", args=[r.id]), {"note": "Help needed"})
        self.assertEqual(sos.status_code, 200)
        self.assertTrue(SafetyAlert.objects.filter(user=self.user, ride=r).exists())
