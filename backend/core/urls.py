from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

urlpatterns = [
    # Main pages
    path("", views.website_home, name="home"),
    path("create-ride/", views.create_ride, name="create_ride"),
    path("rides/", views.rides, name="rides"),
    path("signup/", views.signup, name="signup"),
    path("profile/", views.profile, name="profile"),
    path("wallet/", views.wallet_dashboard, name="wallet"),
    path("captain/", views.captain_portal, name="captain_portal"),
    path("safety/", views.safety_center, name="safety_center"),
    path(
        "safety/contacts/<int:contact_id>/delete/",
        views.delete_emergency_contact,
        name="delete_emergency_contact",
    ),
    path(
        "login/",
        auth_views.LoginView.as_view(
            template_name="core/login.html",
            redirect_authenticated_user=False,
        ),
        name="login",
    ),
    path(
        "logout/",
        auth_views.LogoutView.as_view(),
        name="logout",
    ),
    # Ride CRUD & Live Tracking
    path("rides/<int:ride_id>/track/", views.track_ride, name="track_ride"),
    path("rides/<int:ride_id>/receipt/", views.ride_receipt, name="ride_receipt"),
    path("rides/<int:ride_id>/edit/", views.update_ride, name="update_ride"),
    path("rides/<int:ride_id>/delete/", views.delete_ride, name="delete_ride"),
    # API endpoints
    path("api/", views.home, name="api-home"),
    path("api/estimate-fare/", views.estimate_fare_api, name="estimate_fare_api"),
    path("api/coupons/validate/", views.validate_coupon_api, name="validate_coupon_api"),
    path("api/rides/create/", views.create_ride_api, name="create_ride_api"),
    path("api/rides/<int:ride_id>/status/", views.ride_status_api, name="ride_status_api"),
    path("api/rides/<int:ride_id>/advance/", views.advance_ride_api, name="advance_ride_api"),
    path("api/rides/<int:ride_id>/cancel/", views.cancel_ride_api, name="cancel_ride_api"),
    path("api/rides/<int:ride_id>/rate/", views.rate_ride_api, name="rate_ride_api"),
    path("api/rides/<int:ride_id>/sos/", views.trigger_sos_api, name="trigger_sos_api"),
    path("api/wallet/topup/", views.wallet_topup_api, name="wallet_topup_api"),
    path("api/wallet/redeem-coins/", views.redeem_coins_api, name="redeem_coins_api"),
    path("api/pass/purchase/", views.purchase_pass_api, name="purchase_pass_api"),
    path("api/saved-places/", views.saved_places_api, name="saved_places_api"),
    path("api/saved-places/<int:place_id>/delete/", views.delete_saved_place_api, name="delete_saved_place_api"),
    path("api/captain/toggle-online/", views.captain_toggle_online_api, name="captain_toggle_online_api"),
    path("api/captain/rides/<int:ride_id>/action/", views.captain_ride_action_api, name="captain_ride_action_api"),
]
