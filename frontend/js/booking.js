document.addEventListener("DOMContentLoaded", function () {
    const rideForm = document.getElementById("rideBookingForm");
    if (!rideForm) return;

    // Form input elements
    const fullNameInput = document.getElementById("fullName");
    const phoneInput = document.getElementById("phone");
    const pickupInput = document.getElementById("pickup");
    const destinationInput = document.getElementById("destination");
    const rideTypeSelect = document.getElementById("rideType");
    const serviceCategoryInput = document.getElementById("serviceCategory");

    const pickupLatInput = document.getElementById("pickupLat");
    const pickupLngInput = document.getElementById("pickupLng");
    const destLatInput = document.getElementById("destLat");
    const destLngInput = document.getElementById("destLng");

    // Parcel fields
    const parcelDetailsPanel = document.getElementById("parcelDetailsPanel");
    const receiverNameInput = document.getElementById("receiverName");
    const receiverPhoneInput = document.getElementById("receiverPhone");
    const packageTypeSelect = document.getElementById("packageType");
    const packageWeightInput = document.getElementById("packageWeight");
    const deliveryNotesInput = document.getElementById("deliveryNotes");

    // Schedule & Payment
    const scheduleToggle = document.getElementById("scheduleToggle");
    const scheduledForInput = document.getElementById("scheduledFor");
    const paymentMethodSelect = document.getElementById("paymentMethod");

    // Promo elements
    const promoCodeInput = document.getElementById("promoCodeInput");
    const applyPromoBtn = document.getElementById("applyPromoBtn");
    const promoFeedback = document.getElementById("promoFeedback");
    const promoPillBtns = document.querySelectorAll(".promo-pill-btn");

    // Summary display elements
    const summaryPickup = document.getElementById("summaryPickup");
    const summaryDestination = document.getElementById("summaryDestination");
    const summaryRideType = document.getElementById("summaryRideType");
    const summaryRideDesc = document.getElementById("summaryRideDesc");
    const summaryVehicleIcon = document.getElementById("summaryVehicleIcon");
    const summaryDistance = document.getElementById("summaryDistance");
    const summaryEta = document.getElementById("summaryEta");
    const summaryFare = document.getElementById("summaryFare");
    const breakdownBase = document.getElementById("breakdownBase");
    const breakdownDistance = document.getElementById("breakdownDistance");
    const breakdownDiscountRow = document.getElementById("breakdownDiscountRow");
    const breakdownDiscount = document.getElementById("breakdownDiscount");
    const mapDistanceLabel = document.getElementById("mapDistanceLabel");

    const rideTypeCards = document.querySelectorAll(".ride-type-card");
    const modeTabBtns = document.querySelectorAll(".mode-tab-btn");

    const vehicleTierMeta = {
        bike: {
            title: "GoBike",
            desc: "Fastest & economical • 1 Seat",
            icon: "bi-bicycle",
        },
        auto: {
            title: "GoAuto",
            desc: "Everyday city transit • 3 Seats",
            icon: "bi-fuel-pump-fill",
        },
        car: {
            title: "GoCar",
            desc: "Air-conditioned comfort • 4 Seats",
            icon: "bi-car-front-fill",
        },
        parcel: {
            title: "GoParcel",
            desc: "Instant city parcel delivery • Up to 10 kg",
            icon: "bi-box-seam-fill",
        },
    };

    const landmarks = Array.isArray(window.GOFLOW_LANDMARKS) ? window.GOFLOW_LANDMARKS : [];
    let activePromoCode = "";
    let latestEstimates = null;
    let estimateDebounce = null;

    // --- Populate Landmarks Datalist & Quick Chips ---
    const landmarksDatalist = document.getElementById("landmarksDatalist");
    const landmarkChipsRow = document.getElementById("landmarkChipsRow");
    if (landmarksDatalist && landmarks.length) {
        landmarks.forEach(lm => {
            const opt = document.createElement("option");
            opt.value = lm.name;
            landmarksDatalist.appendChild(opt);
        });
    }
    if (landmarkChipsRow && landmarks.length) {
        const label = document.createElement("span");
        label.className = "small fw-bold text-muted me-1";
        label.textContent = "Hubs:";
        landmarkChipsRow.appendChild(label);

        landmarks.slice(0, 5).forEach(lm => {
            const btn = document.createElement("button");
            btn.type = "button";
            btn.className = "landmark-chip";
            btn.textContent = lm.name;
            btn.addEventListener("click", () => {
                if (pickupInput && !pickupInput.value.trim()) {
                    pickupInput.value = lm.name;
                    if (pickupLatInput) pickupLatInput.value = lm.lat;
                    if (pickupLngInput) pickupLngInput.value = lm.lng;
                } else if (destinationInput) {
                    destinationInput.value = lm.name;
                    if (destLatInput) destLatInput.value = lm.lat;
                    if (destLngInput) destLngInput.value = lm.lng;
                }
                syncCoordsFromLandmark(pickupInput?.value, true);
                syncCoordsFromLandmark(destinationInput?.value, false);
                updateSummary();
                scheduleEstimate();
            });
            landmarkChipsRow.appendChild(btn);
        });
    }

    function syncCoordsFromLandmark(text, isPickup) {
        if (!text) return;
        const match = landmarks.find(lm => lm.name.toLowerCase() === text.trim().toLowerCase());
        if (match) {
            if (isPickup) {
                if (pickupLatInput) pickupLatInput.value = match.lat;
                if (pickupLngInput) pickupLngInput.value = match.lng;
            } else {
                if (destLatInput) destLatInput.value = match.lat;
                if (destLngInput) destLngInput.value = match.lng;
            }
        }
    }

    // --- Interactive Leaflet Map Setup ---
    let map = null;
    let pickupMarker = null;
    let destMarker = null;
    let currentPosMarker = null;
    let currentPosRing = null;
    let captainLayer = null;
    let routeLine = null;
    const mapEl = document.getElementById("bookingMap");

    async function reverseGeocode(lat, lng) {
        try {
            const resp = await fetch(
                `https://nominatim.openstreetmap.org/reverse?format=jsonv2&lat=${lat}&lon=${lng}&zoom=16`,
                { headers: { Accept: "application/json" } }
            );
            if (!resp.ok) return null;
            const data = await resp.json();
            if (data && data.address) {
                const a = data.address;
                const parts = [
                    a.road || a.neighbourhood || a.suburb || a.hamlet,
                    a.city || a.town || a.village || a.state_district,
                ].filter(Boolean);
                if (parts.length) return parts.join(", ");
            }
            if (data && data.display_name) {
                return data.display_name.split(",").slice(0, 2).join(",").trim();
            }
        } catch (err) {
            // Ignore reverse geocode errors offline
        }
        return null;
    }

    function showNearbyCaptains(lat, lng) {
        if (!map || typeof window.L === "undefined") return;
        if (captainLayer) {
            map.removeLayer(captainLayer);
        }
        captainLayer = L.layerGroup().addTo(map);
        const offsets = [
            { dLat: 0.0032, dLng: 0.0028, label: "GoBike Captain (2 min)" },
            { dLat: -0.0025, dLng: 0.0036, label: "GoAuto Captain (4 min)" },
            { dLat: 0.0018, dLng: -0.0034, label: "GoCar Captain (5 min)" },
        ];
        offsets.forEach(o => {
            L.circleMarker([lat + o.dLat, lng + o.dLng], {
                radius: 6,
                color: "#0F172A",
                weight: 2,
                fillColor: "#F59E0B",
                fillOpacity: 0.95,
            }).addTo(captainLayer).bindPopup(o.label);
        });
    }

    function showCurrentLocationOnMap(lat, lng, accuracyMeters = 120) {
        if (!map || typeof window.L === "undefined") return;
        if (currentPosRing) map.removeLayer(currentPosRing);
        if (currentPosMarker) map.removeLayer(currentPosMarker);

        currentPosRing = L.circle([lat, lng], {
            radius: Math.min(Math.max(accuracyMeters, 45), 350),
            color: "#2563EB",
            weight: 1,
            fillColor: "#3B82F6",
            fillOpacity: 0.14,
        }).addTo(map);

        currentPosMarker = L.marker([lat, lng], {
            icon: L.divIcon({
                className: "",
                html: '<div class="user-gps-pulse" title="Your Current Location"></div>',
                iconSize: [16, 16],
                iconAnchor: [8, 8],
            }),
        }).addTo(map).bindPopup("Your Current Location");

        showNearbyCaptains(lat, lng);
    }

    if (mapEl && typeof window.L !== "undefined") {
        map = L.map("bookingMap", { zoomControl: true }).setView([12.9716, 77.5946], 13);
        const primaryTiles = L.tileLayer(
            "https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}",
            {
                attribution: "Tiles &copy; Esri",
                maxZoom: 19,
            }
        );
        let switchedToFallback = false;
        primaryTiles.on("tileerror", function () {
            if (!switchedToFallback) {
                switchedToFallback = true;
                map.removeLayer(primaryTiles);
                const fallbackTiles = L.tileLayer(
                    "https://{s}.tile.openstreetmap.fr/hot/{z}/{x}/{y}.png",
                    { attribution: "&copy; OpenStreetMap HOT", maxZoom: 19 }
                );
                fallbackTiles.on("tileerror", function () {
                    mapEl.classList.add("map-grid-fallback");
                });
                fallbackTiles.addTo(map);
            }
        });
        primaryTiles.addTo(map);

        // Allow tapping directly on map to pick destination (or pickup if empty)
        map.on("click", async function (e) {
            const lat = Number(e.latlng.lat.toFixed(5));
            const lng = Number(e.latlng.lng.toFixed(5));
            const placeName = (await reverseGeocode(lat, lng)) || `Pinned (${lat}, ${lng})`;

            if (pickupInput && !pickupInput.value.trim()) {
                pickupInput.value = placeName;
                if (pickupLatInput) pickupLatInput.value = lat;
                if (pickupLngInput) pickupLngInput.value = lng;
            } else if (destinationInput) {
                destinationInput.value = placeName;
                if (destLatInput) destLatInput.value = lat;
                if (destLngInput) destLngInput.value = lng;
            }
            updateSummary();
            updateMapVisuals();
            scheduleEstimate();
        });
    }

    function updateMapVisuals() {
        if (!map || typeof window.L === "undefined") return;
        const pLat = parseFloat(pickupLatInput?.value);
        const pLng = parseFloat(pickupLngInput?.value);
        const dLat = parseFloat(destLatInput?.value);
        const dLng = parseFloat(destLngInput?.value);

        if (!isNaN(pLat) && !isNaN(pLng)) {
            if (!pickupMarker) {
                pickupMarker = L.circleMarker([pLat, pLng], {
                    radius: 9,
                    color: "#FFFFFF",
                    weight: 3,
                    fillColor: "#22C55E",
                    fillOpacity: 1,
                }).addTo(map).bindPopup("Pickup");
            } else {
                pickupMarker.setLatLng([pLat, pLng]);
            }
        }

        if (!isNaN(dLat) && !isNaN(dLng)) {
            if (!destMarker) {
                destMarker = L.circleMarker([dLat, dLng], {
                    radius: 9,
                    color: "#FFFFFF",
                    weight: 3,
                    fillColor: "#FF6B2C",
                    fillOpacity: 1,
                }).addTo(map).bindPopup("Destination");
            } else {
                destMarker.setLatLng([dLat, dLng]);
            }
        }

        if (!isNaN(pLat) && !isNaN(pLng) && !isNaN(dLat) && !isNaN(dLng)) {
            const pts = [[pLat, pLng], [dLat, dLng]];
            if (!routeLine) {
                routeLine = L.polyline(pts, {
                    color: "#FF6B2C",
                    weight: 4,
                    dashArray: "8, 6",
                }).addTo(map);
            } else {
                routeLine.setLatLngs(pts);
            }
            map.fitBounds(routeLine.getBounds(), { padding: [36, 36] });
        } else if (!isNaN(pLat) && !isNaN(pLng)) {
            map.setView([pLat, pLng], 15);
        }
    }

    // --- Saved Places Click Handling ---
    document.querySelectorAll(".saved-place-chip").forEach(chip => {
        chip.addEventListener("click", () => {
            const addr = chip.dataset.address;
            const lat = chip.dataset.lat;
            const lng = chip.dataset.lng;
            if (pickupInput && !pickupInput.value.trim()) {
                pickupInput.value = addr;
                if (pickupLatInput) pickupLatInput.value = lat;
                if (pickupLngInput) pickupLngInput.value = lng;
            } else if (destinationInput) {
                destinationInput.value = addr;
                if (destLatInput) destLatInput.value = lat;
                if (destLngInput) destLngInput.value = lng;
            }
            updateSummary();
            updateMapVisuals();
            scheduleEstimate();
        });
    });

    // --- GPS Locate Me & Auto Current Location ---
    const locateBtn = document.getElementById("useCurrentLocationBtn");

    async function detectCurrentLocation({ fillPickup = true, silent = false } = {}) {
        const fallbackHub = landmarks[0] || { name: "MG Road Metro Station", lat: 12.9756, lng: 77.6066 };

        const applyCoordinates = async (lat, lng, accuracy, isRealGps) => {
            showCurrentLocationOnMap(lat, lng, accuracy);
            if (map && (!destLatInput?.value || !pickupLatInput?.value)) {
                map.setView([lat, lng], 15);
            }

            let resolvedLabel = fallbackHub.name;
            if (isRealGps) {
                const geocoded = await reverseGeocode(lat, lng);
                resolvedLabel = geocoded || `Current Location (${lat.toFixed(4)}, ${lng.toFixed(4)})`;
            }

            if (fillPickup && pickupInput && (!pickupInput.value.trim() || !silent)) {
                pickupInput.value = resolvedLabel;
                if (pickupLatInput) pickupLatInput.value = lat.toFixed(5);
                if (pickupLngInput) pickupLngInput.value = lng.toFixed(5);
                updateSummary();
                updateMapVisuals();
                scheduleEstimate();
            }

            if (mapDistanceLabel && (!destinationInput || !destinationInput.value.trim())) {
                mapDistanceLabel.textContent = isRealGps
                    ? "Live GPS centered • Tap map or enter drop"
                    : "Tap map or enter pickup & drop";
            }
        };

        if (!navigator.geolocation) {
            await applyCoordinates(fallbackHub.lat, fallbackHub.lng, 200, false);
            return;
        }

        if (locateBtn && !silent) {
            locateBtn.disabled = true;
            locateBtn.innerHTML = '<i class="bi bi-hourglass-split"></i> Locating...';
        }

        navigator.geolocation.getCurrentPosition(
            async pos => {
                await applyCoordinates(pos.coords.latitude, pos.coords.longitude, pos.coords.accuracy, true);
                if (locateBtn && !silent) {
                    locateBtn.disabled = false;
                    locateBtn.innerHTML = '<i class="bi bi-crosshair"></i> Locate Me';
                }
            },
            async () => {
                await applyCoordinates(fallbackHub.lat, fallbackHub.lng, 250, false);
                if (locateBtn && !silent) {
                    locateBtn.disabled = false;
                    locateBtn.innerHTML = '<i class="bi bi-crosshair"></i> Locate Me';
                }
            },
            { enableHighAccuracy: true, timeout: 6000, maximumAge: 60000 }
        );
    }

    if (locateBtn) {
        locateBtn.addEventListener("click", () => detectCurrentLocation({ fillPickup: true, silent: false }));
    }

    // Automatically center map on the user's current location on page load
    detectCurrentLocation({ fillPickup: !(pickupInput && pickupInput.value.trim()), silent: true });

    const swapBtn = document.getElementById("swapLocationsBtn");
    if (swapBtn) {
        swapBtn.addEventListener("click", () => {
            if (!pickupInput || !destinationInput) return;
            const tmpVal = pickupInput.value;
            pickupInput.value = destinationInput.value;
            destinationInput.value = tmpVal;

            if (pickupLatInput && destLatInput && pickupLngInput && destLngInput) {
                const tLat = pickupLatInput.value;
                const tLng = pickupLngInput.value;
                pickupLatInput.value = destLatInput.value;
                pickupLngInput.value = destLngInput.value;
                destLatInput.value = tLat;
                destLngInput.value = tLng;
            }
            updateSummary();
            scheduleEstimate();
        });
    }

    // --- Service Mode Tabs (Ride vs Parcel) ---
    function setServiceMode(mode) {
        const isParcel = mode === "parcel";
        if (serviceCategoryInput) serviceCategoryInput.value = isParcel ? "parcel" : "ride";
        modeTabBtns.forEach(btn => btn.classList.toggle("active", btn.dataset.mode === mode));
        if (parcelDetailsPanel) parcelDetailsPanel.classList.toggle("d-none", !isParcel);

        if (isParcel && rideTypeSelect) {
            rideTypeSelect.value = "parcel";
            syncCardsWithSelect("parcel");
        } else if (!isParcel && rideTypeSelect && rideTypeSelect.value === "parcel") {
            rideTypeSelect.value = "bike";
            syncCardsWithSelect("bike");
        }
        updateSummary();
        scheduleEstimate();
    }

    modeTabBtns.forEach(btn => {
        btn.addEventListener("click", () => setServiceMode(btn.dataset.mode));
    });

    // --- Schedule Toggle ---
    if (scheduleToggle && scheduledForInput) {
        scheduleToggle.addEventListener("change", () => {
            scheduledForInput.classList.toggle("d-none", scheduleToggle.value !== "later");
        });
    }

    // --- Live Fare Estimation API ---
    async function fetchFareEstimate() {
        const pickup = pickupInput?.value.trim() || "";
        const destination = destinationInput?.value.trim() || "";

        if (!pickup || !destination || pickup.toLowerCase() === destination.toLowerCase()) {
            latestEstimates = null;
            updateFareDisplays();
            return;
        }

        syncCoordsFromLandmark(pickup, true);
        syncCoordsFromLandmark(destination, false);
        updateMapVisuals();

        const params = new URLSearchParams({
            pickup,
            destination,
            promo_code: activePromoCode,
        });
        if (pickupLatInput?.value) params.set("pickup_lat", pickupLatInput.value);
        if (pickupLngInput?.value) params.set("pickup_lng", pickupLngInput.value);
        if (destLatInput?.value) params.set("dest_lat", destLatInput.value);
        if (destLngInput?.value) params.set("dest_lng", destLngInput.value);
        if (packageWeightInput?.value) params.set("package_weight_kg", packageWeightInput.value);

        try {
            const resp = await fetch("/api/estimate-fare/?" + params.toString(), {
                credentials: "same-origin",
            });
            if (!resp.ok) return;
            const data = await resp.json();
            if (data.success) {
                latestEstimates = data;
                updateFareDisplays();
            }
        } catch (err) {
            // Silent fallback when offline
        }
    }

    function scheduleEstimate() {
        clearTimeout(estimateDebounce);
        estimateDebounce = setTimeout(fetchFareEstimate, 220);
    }

    function updateFareDisplays() {
        const tiers = latestEstimates?.tiers || null;

        ["bike", "auto", "car", "parcel"].forEach(key => {
            const fareEl = document.getElementById(`fare-${key}`);
            const etaEl = document.getElementById(`eta-${key}`);
            if (tiers && tiers[key]) {
                if (fareEl) fareEl.textContent = `₹${Math.round(tiers[key].total_fare)}`;
                if (etaEl) etaEl.textContent = `${tiers[key].eta_min} min`;
            } else {
                if (fareEl) fareEl.textContent = "₹ --";
            }
        });

        const selectedVal = rideTypeSelect?.value || "";
        if (tiers && selectedVal && tiers[selectedVal]) {
            const t = tiers[selectedVal];
            if (summaryFare) summaryFare.textContent = `₹${Math.round(t.total_fare)}`;
            if (summaryDistance) summaryDistance.textContent = `${t.distance_km} km`;
            if (summaryEta) summaryEta.textContent = `${t.estimated_duration_min} min trip`;
            if (breakdownBase) breakdownBase.textContent = `₹${t.base_fare.toFixed(0)}`;
            if (breakdownDistance) breakdownDistance.textContent = `₹${t.distance_fare.toFixed(0)}`;
            if (mapDistanceLabel) {
                mapDistanceLabel.textContent = `${t.distance_km} km • ~${t.estimated_duration_min} mins`;
            }

            if (breakdownDiscountRow && breakdownDiscount) {
                if (t.discount_amount > 0) {
                    breakdownDiscountRow.classList.remove("d-none");
                    breakdownDiscount.textContent = `- ₹${t.discount_amount.toFixed(0)}`;
                } else {
                    breakdownDiscountRow.classList.add("d-none");
                }
            }

            if (promoFeedback && activePromoCode) {
                promoFeedback.textContent = t.coupon_message || "";
                promoFeedback.className = "small fw-semibold mb-2 " + (t.coupon_valid ? "text-success" : "text-danger");
            }
        } else {
            if (summaryFare) summaryFare.textContent = "₹ --";
            if (summaryDistance) summaryDistance.textContent = latestEstimates ? `${latestEstimates.distance_km} km` : "-- km";
            if (summaryEta) summaryEta.textContent = "-- min";
            if (breakdownBase) breakdownBase.textContent = "₹ --";
            if (breakdownDistance) breakdownDistance.textContent = "₹ --";
            if (mapDistanceLabel && latestEstimates) {
                mapDistanceLabel.textContent = `Route distance: ${latestEstimates.distance_km} km`;
            }
        }
    }

    function updateSummary() {
        if (summaryPickup && pickupInput) {
            const val = pickupInput.value.trim();
            summaryPickup.textContent = val || "Where should we pick you up?";
            summaryPickup.classList.toggle("is-placeholder", !val);
            summaryPickup.classList.toggle("active", !!val);
        }

        if (summaryDestination && destinationInput) {
            const val = destinationInput.value.trim();
            summaryDestination.textContent = val || "Where are you going?";
            summaryDestination.classList.toggle("is-placeholder", !val);
            summaryDestination.classList.toggle("active", !!val);
        }

        if (summaryRideType && summaryRideDesc && summaryVehicleIcon && rideTypeSelect) {
            const selectedVal = rideTypeSelect.value;
            if (selectedVal && vehicleTierMeta[selectedVal]) {
                const meta = vehicleTierMeta[selectedVal];
                summaryRideType.textContent = meta.title;
                summaryRideDesc.textContent = meta.desc;
                summaryVehicleIcon.innerHTML = `<i class="bi ${meta.icon}"></i>`;
            } else {
                summaryRideType.textContent = "Select a ride tier";
                summaryRideDesc.textContent = "Choose Bike, Auto, Car, or Parcel";
                summaryVehicleIcon.innerHTML = `<i class="bi bi-compass"></i>`;
            }
        }
        updateFareDisplays();
    }

    function syncCardsWithSelect(value) {
        rideTypeCards.forEach(card => {
            const isMatch = card.getAttribute("data-value") === value;
            card.classList.toggle("selected", isMatch);
            card.setAttribute("aria-checked", isMatch ? "true" : "false");
        });
    }

    function resetRideTypeCards() {
        rideTypeCards.forEach(card => {
            card.classList.remove("selected");
            card.setAttribute("aria-checked", "false");
        });
    }

    rideTypeCards.forEach(card => {
        function selectThisCard() {
            const value = card.getAttribute("data-value");
            if (rideTypeSelect) {
                rideTypeSelect.value = value;
                rideTypeSelect.dispatchEvent(new Event("change", { bubbles: true }));
            }
            if (value === "parcel") {
                setServiceMode("parcel");
            } else if (serviceCategoryInput && serviceCategoryInput.value === "parcel") {
                setServiceMode("ride");
            }
            syncCardsWithSelect(value);
            updateSummary();
            const rideTypeError = document.getElementById("rideTypeError");
            if (rideTypeError) rideTypeError.textContent = "";
        }

        card.addEventListener("click", selectThisCard);
        card.addEventListener("keydown", e => {
            if (e.key === "Enter" || e.key === " ") {
                e.preventDefault();
                selectThisCard();
            }
        });
    });

    if (rideTypeSelect) {
        rideTypeSelect.addEventListener("change", () => {
            syncCardsWithSelect(rideTypeSelect.value);
            if (rideTypeSelect.value === "parcel") {
                if (serviceCategoryInput) serviceCategoryInput.value = "parcel";
                if (parcelDetailsPanel) parcelDetailsPanel.classList.remove("d-none");
            }
            updateSummary();
            const rideTypeError = document.getElementById("rideTypeError");
            if (rideTypeError && rideTypeSelect.value !== "") {
                rideTypeError.textContent = "";
            }
        });
    }

    // Promo code apply & pills
    if (applyPromoBtn && promoCodeInput) {
        applyPromoBtn.addEventListener("click", () => {
            activePromoCode = promoCodeInput.value.trim().toUpperCase();
            promoCodeInput.value = activePromoCode;
            if (!activePromoCode && promoFeedback) {
                promoFeedback.textContent = "";
            }
            fetchFareEstimate();
        });
    }

    promoPillBtns.forEach(btn => {
        btn.addEventListener("click", () => {
            activePromoCode = btn.dataset.code;
            if (promoCodeInput) promoCodeInput.value = activePromoCode;
            fetchFareEstimate();
        });
    });

    // Prevent typing numbers in full name
    if (fullNameInput) {
        fullNameInput.addEventListener("input", function () {
            this.value = this.value.replace(/[0-9]/g, "");
        });
    }

    [
        { input: fullNameInput, errorId: "nameError" },
        { input: phoneInput, errorId: "phoneError" },
        { input: pickupInput, errorId: "pickupError" },
        { input: destinationInput, errorId: "destinationError" },
    ].forEach(field => {
        if (field.input) {
            field.input.addEventListener("input", () => {
                updateSummary();
                if (field.input === pickupInput || field.input === destinationInput) {
                    scheduleEstimate();
                }
                const err = document.getElementById(field.errorId);
                if (err && field.input.value.trim() !== "") err.textContent = "";
            });
        }
    });

    if (packageWeightInput) {
        packageWeightInput.addEventListener("input", scheduleEstimate);
    }

    function getCookie(name) {
        const cookies = document.cookie ? document.cookie.split(";") : [];
        for (const cookie of cookies) {
            const trimmedCookie = cookie.trim();
            if (trimmedCookie.startsWith(name + "=")) {
                return decodeURIComponent(trimmedCookie.substring(name.length + 1));
            }
        }
        return null;
    }

    // Initialize prefilled mode & estimates on load
    if (serviceCategoryInput && serviceCategoryInput.value === "parcel") {
        setServiceMode("parcel");
    } else if (rideTypeSelect && !rideTypeSelect.value) {
        rideTypeSelect.value = "bike";
        syncCardsWithSelect("bike");
    }
    updateSummary();
    if (pickupInput?.value.trim() && destinationInput?.value.trim()) {
        fetchFareEstimate();
    }

    // Form Submission
    rideForm.addEventListener("submit", async function (event) {
        event.preventDefault();

        const fullName = fullNameInput?.value.trim() || "";
        const phone = phoneInput?.value.trim() || "";
        const pickup = pickupInput?.value.trim() || "";
        const destination = destinationInput?.value.trim() || "";
        const rideType = rideTypeSelect?.value || "";
        const mode = serviceCategoryInput?.value || "ride";

        const errors = {
            name: document.getElementById("nameError"),
            phone: document.getElementById("phoneError"),
            pickup: document.getElementById("pickupError"),
            destination: document.getElementById("destinationError"),
            rideType: document.getElementById("rideTypeError"),
            receiverName: document.getElementById("receiverNameError"),
            receiverPhone: document.getElementById("receiverPhoneError"),
        };

        const successMessage = document.getElementById("successMessage");
        Object.values(errors).forEach(el => {
            if (el) el.textContent = "";
        });

        if (successMessage) {
            successMessage.innerHTML = "";
            successMessage.classList.remove("visible", "error-state");
        }

        let isValid = true;

        if (!/^[a-zA-Z\s]+$/.test(fullName)) {
            if (errors.name) {
                errors.name.textContent = fullName
                    ? "Name can only contain alphabet characters."
                    : "Please enter your full name.";
            }
            isValid = false;
        }

        if (!/^[0-9]{10}$/.test(phone)) {
            if (errors.phone) errors.phone.textContent = "Please enter a valid 10-digit phone number.";
            isValid = false;
        }

        if (!pickup) {
            if (errors.pickup) errors.pickup.textContent = "Please enter your pickup location.";
            isValid = false;
        }

        if (!destination) {
            if (errors.destination) errors.destination.textContent = "Please enter your destination.";
            isValid = false;
        }

        if (pickup && destination && pickup.toLowerCase() === destination.toLowerCase()) {
            if (errors.destination) errors.destination.textContent = "Pickup and destination cannot be the same.";
            isValid = false;
        }

        if (!rideType || !vehicleTierMeta[rideType]) {
            if (errors.rideType) errors.rideType.textContent = "Please select a ride type.";
            isValid = false;
        }

        if (mode === "parcel") {
            const rName = receiverNameInput?.value.trim() || "";
            const rPhone = receiverPhoneInput?.value.trim() || "";
            if (!rName) {
                if (errors.receiverName) errors.receiverName.textContent = "Receiver name is required.";
                isValid = false;
            }
            if (!/^[0-9]{10}$/.test(rPhone)) {
                if (errors.receiverPhone) errors.receiverPhone.textContent = "Enter a valid 10-digit receiver phone.";
                isValid = false;
            }
        }

        if (!isValid) return;

        const submitButton = document.getElementById("submitRideBtn") || rideForm.querySelector('button[type="submit"]');
        if (submitButton) submitButton.disabled = true;

        try {
            const csrfToken = getCookie("csrftoken");
            if (!csrfToken) {
                throw new Error("Django CSRF token is missing. Please refresh the booking page.");
            }

            const payload = {
                customer_name: fullName,
                phone: phone,
                pickup_location: pickup,
                destination: destination,
                ride_type: vehicleTierMeta[rideType].title,
                service_category: mode,
                payment_method: paymentMethodSelect?.value || "cash",
                promo_code: activePromoCode,
                pickup_lat: pickupLatInput?.value || "",
                pickup_lng: pickupLngInput?.value || "",
                dest_lat: destLatInput?.value || "",
                dest_lng: destLngInput?.value || "",
                scheduled_for: scheduleToggle?.value === "later" ? (scheduledForInput?.value || "") : "",
                receiver_name: receiverNameInput?.value.trim() || "",
                receiver_phone: receiverPhoneInput?.value.trim() || "",
                package_type: packageTypeSelect?.value || "",
                package_weight_kg: packageWeightInput?.value || "",
                delivery_notes: deliveryNotesInput?.value.trim() || "",
            };

            const formData = new URLSearchParams(payload);
            const response = await fetch("/api/rides/create/", {
                method: "POST",
                headers: {
                    "Content-Type": "application/x-www-form-urlencoded;charset=UTF-8",
                    "X-CSRFToken": csrfToken,
                },
                credentials: "same-origin",
                body: formData.toString(),
            });

            const result = await response.json();
            if (!response.ok || !result.success) {
                throw new Error(result.message || "Unable to save your ride.");
            }

            if (successMessage) {
                successMessage.innerHTML = `
                    <div class="d-flex justify-content-between align-items-center flex-wrap gap-3">
                        <div>
                            <div class="fw-extrabold fs-6 mb-1">
                                <i class="bi bi-check-circle-fill me-1"></i>
                                Booking #${result.ride_id} Confirmed! (${result.status})
                            </div>
                            <div class="small">
                                Share 4-Digit Start OTP PIN: <span class="badge bg-dark fs-6 px-2 py-1 ms-1">${result.otp_pin}</span>
                                &nbsp;•&nbsp; Fare: <strong>₹${result.total_fare}</strong>
                            </div>
                        </div>
                        <a href="${result.track_url}" class="btn btn-primary-goflow btn-sm px-3 py-2 fw-bold">
                            Track Live Ride <i class="bi bi-arrow-right ms-1"></i>
                        </a>
                    </div>
                `;
                successMessage.classList.add("visible");
                successMessage.scrollIntoView({ behavior: "smooth", block: "nearest" });
            }

            rideForm.reset();
            resetRideTypeCards();
            if (rideTypeSelect) {
                rideTypeSelect.value = "bike";
                syncCardsWithSelect("bike");
            }
            updateSummary();
        } catch (error) {
            if (successMessage) {
                successMessage.textContent = error.message;
                successMessage.classList.add("visible", "error-state");
            } else {
                alert(error.message);
            }
        } finally {
            if (submitButton) submitButton.disabled = false;
        }
    });
});
