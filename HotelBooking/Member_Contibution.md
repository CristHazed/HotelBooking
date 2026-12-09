# Member Contribution Record

**Project:** Hotel Booking Simulator  
**Course:** P ELEC 1 – Object-Oriented Programming 

---

## 1. Cristian Lino C. Luces

### Assigned Responsibilities
* Architect the Django project structure, database models, URL routing, and end-to-end backend business workflows.
* Implement core OOP business rules, custom exception handling, form validation, and automated testing.
* Develop administrative management dashboards, manual booking controls, receipt generation, and profile management.
* Manage GitHub repository integration, production branch merges, and final project packaging.

### Completed Features & Deliverables
* **Core Backend Architecture (`HotelBooking/settings.py`, `App/urls.py`, `App/views.py`, `App/forms.py`):** Configured application routing, session/authentication workflows, form validation, and view controllers across all guest and admin endpoints.
* **Exception Handling & Validation (`App/exceptions.py`, `App/models.py`):** Implemented custom exception classes and validation guards to prevent overlapping room reservations and invalid booking states.
* **Admin Dashboard & Manual Operations (`admin_dashboard.html`, `manual_book.html`, `App/admin.py`):** Built administrative interfaces for managing rooms, reservations, itineraries, and manual walk-in bookings.
* **Booking Confirmation, Receipts & User Profile (`confirmation.html`, `receipt.html`, `profile.html`, `profile.css`, `user_info.html`):** Developed post-booking summary workflows, itemized digital receipts, and guest profile management.
* **Quality Assurance & Repository Management (`App/tests.py`, `requirements.txt`):** Created automated Django test cases and coordinated branch merges into `production`.

---

## 2. Carl James D. Oño

### Assigned Responsibilities
* Conceptualize the overall Lushiux Hotel brand inspiration and design the official hotel logo assets.
* Design and build the public landing page and brand storytelling sections (About Us, Experiences, Suites, and Contact/Support).
* Establish initial header and footer components and curate high-resolution visual assets for public pages.

### Completed Features & Deliverables
* **Brand Inspiration & Logo Design (`hotel-logo.webp`, `lushiux-hotel-gold-logo.webp`, `lushiux-requested-logo.png`):** Provided the creative inspiration for Lushiux Hotel's luxury highland-canopy concept and designed the official hotel logos used across the header, footer, and authentication pages.
* **Landing Page (`landing.html`, `landing.css`):** Designed the hero showcase, visual branding, and responsive landing page introducing Lushiux Hotel at Highland Canopy Ridge, Cebu.
* **Public Showcase Sections & Pages (`landing.html`, `about.html`, `about.css`):** Built the **About Us**, **Experiences**, **Suites** preview, and **Contact Us / Support** sections along with the dedicated **About Us** page (`about.html`) and curated imagery (`App/static/assets/Images/`).
* **Header & Footer Structure (`landing.html`, `landing.css`):** Created the initial navigation bar and footer layout used across the public entry experience.

---

## 3. John Kelsey B. Ouano

### Assigned Responsibilities
* Build the post-login guest home interface and room browsing experience.
* Implement the reservation payment interface and guest booking history view (`My Bookings`).
* Upload and populate suite photography assets in the system.

### Completed Features & Deliverables
* **Post-Login Home & Room Browsing (`home.html`, `home.css`, `homepage.css`, `room_detail.html`):** Developed the authenticated guest home page displaying available suites, room details, and booking entry points.
* **My Bookings Dashboard (`my_bookings.html`, `my_bookings.css`, `my_bookings.js`):** Built the guest reservation management view displaying active and past bookings, reservation numbers, and status details.
* **Payment Page (`payment_page.html`):** Implemented the simulated checkout and payment interface for confirming hotel reservations.
* **Suite Photo Uploading (`media/rooms/`, `media/rooms/gallery/`):** Uploaded and assigned suite gallery images across room listings in the application.

---

## 4. Pierre Dwayne A. Pepito

### Assigned Responsibilities
* Implement object-oriented room inheritance hierarchies and polymorphic pricing calculation methods in `App/models.py`.
* Develop availability calendar date-fetching logic to display booked and available dates per room.
* Implement reservation cancellation logic to safely release room availability.

### Completed Features & Deliverables
* **Room Subclass Models (`App/models.py`):** Implemented specialized room subclasses (`StandardRoom`, `DeluxeRoom`, `VIPRoom`) inheriting from the base `Room` model to represent distinct room tiers.
* **Polymorphic Rate Calculation (`App/models.py`):** Developed the rate calculation method under the room models to compute nightly totals, capacity rules, and extra guest fees accurately per classification.
* **Calendar Booking Date Fetch (`room_calendar.html`, `App/views.py`, `App/models.py`):** Built the backend logic to query active reservation date ranges and populate room availability calendars.
* **Cancel Booking Function (`App/views.py`, `my_bookings.js`):** Implemented the booking cancellation workflow allowing guests to cancel active reservations and update room availability states.

---

## 5. Clea Jane Coe B. Rosal

### Assigned Responsibilities
* Design and implement shared guest layout templates (`base.html`, `base.css`) to ensure visual and navigational consistency across guest pages.
* Build the Lushiux Hotel **Terms & Conditions** policy page (`terms.html`) and standardize check-in/check-out schedules across the site.
* Design and style the user authentication interfaces (`login.html`, `signup.html`) as well as categorized itinerary packages (`packs.html`).
* Curate and organize room photography variants (`RoomVariantImage`) across room classifications (`STANDARD`, `DELUXE`, `VIP`).

### Completed Features & Deliverables
* **Shared Guest Base Layout & Navigation (`base.html`, `base.css`):** Unified the header, navigation links, authentication controls, and footer across customer-facing pages.
* **Login & Sign-Up User Interface (`login.html`, `login.css`, `signup.html`, `signup.css`):** Designed and styled responsive authentication pages for guest account access and registration.
* **Terms & Conditions Page (`terms.html`, `views.py`, `urls.py`):** Built and routed the dedicated `/terms/` policy page with interactive section navigation and standardized **2:00 PM Check-In / 11:00 AM Check-Out** hours across both the policy page and site footer.
* **Curated Packages & Inclusions (`packs.html`):** Structured and styled categorized guest itinerary and experience packages tailored to the Cebu highland canopy setting.
* **Room Photo Variants (`media/rooms/variants/`):** Organized high-resolution suite photography sets across room classifications and capacity variants.


