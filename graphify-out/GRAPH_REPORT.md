# Graph Report - FreshRoute  (2026-12-08)

## Corpus Check
- Corpus is ~45,175 words - fits in a single context window. You may not need a graph.

## Summary
- 834 nodes · 2006 edges · 49 communities (24 shown, 25 thin omitted)
- Extraction: 88% EXTRACTED · 12% INFERRED · 0% AMBIGUOUS · INFERRED: 247 edges (avg confidence: 0.92)
- Token cost: 301,192 input · 0 output

## Community Hubs (Navigation)
- Vendored htmx Library
- Courier Delivery Views & URLs
- Project Settings & Entrypoints
- Migrations & Delivery Zones
- Auth, Profile & Ops Templates
- Role-Based Navigation
- Owner Forms & Access Guard
- Customer Ordering Pages
- Money Formatting & Order Admin
- User Model & Roles
- Customer Address Prompt
- Ops Dashboard & Demo Data
- Role & Address Tests
- Menu Admin
- Django App Configs
- Cuisine Filters
- Menu Category Tests
- Admin Inlines & Order Items
- Ops & Opening Hour Tests
- Courier & Zone Admin
- Order Model & Reviews
- Checkout Flow Tests
- Menu Seeding Command
- Menu Products & Cart
- Owner View Tests
- Tailwind Build Setup
- Complaint Admin
- Database ER Diagram
- Motion Effects (fx.js)
- Accounts Migration
- Customer Model Tests
- FreshRoute Logo
- User Model Tests
- Delivery Model Tests
- Custom User Admin

## God Nodes (most connected - your core abstractions)
1. `Order` - 47 edges
2. `Restaurant` - 40 edges
3. `FoodProduct` - 37 edges
4. `User` - 32 edges
5. `Fe()` - 28 edges
6. `oe()` - 27 edges
7. `ee()` - 26 edges
8. `OpeningHour` - 25 edges
9. `Customer` - 24 edges
10. `DeliveryZone` - 24 edges

## Surprising Connections (you probably didn't know these)
- `signup.html (Sign Up page)` --semantically_similar_to--> `_address_modal.html (required delivery address prompt)`  [INFERRED] [semantically similar]
  accounts/templates/accounts/signup.html → customers/templates/customers/_address_modal.html
- `home.html (Customer Profile & address book)` --semantically_similar_to--> `courier_dashboard.html (Courier Dispatch Dashboard)`  [INFERRED] [semantically similar]
  customers/templates/customers/home.html → delivery/templates/delivery/courier_dashboard.html
- `Active Orders & Courier Dispatch (assign_courier)` --semantically_similar_to--> `courier_dashboard.html (Courier Dispatch Dashboard)`  [INFERRED] [semantically similar]
  dashboard/templates/dashboard/ops_dashboard.html → delivery/templates/delivery/courier_dashboard.html
- `restaurants registration/login.html` --semantically_similar_to--> `templates registration/login.html`  [INFERRED] [semantically similar]
  restaurants/templates/registration/login.html → templates/registration/login.html
- `hub()` --uses--> `Order`  [INFERRED]
  FreshRoute/views.py → orders/models.py

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Customer ordering flow: landing page -> cart -> checkout with pay-on-delivery** — orders_templates_orders_index, orders_templates_orders__cart_frcart, orders_templates_orders_checkout, delivery_templates_delivery_courier_dashboard_pay_on_delivery [INFERRED 0.85]
- **Order status lifecycle advanced by restaurant, courier, and ops staff** — database_er_diagram_order_status_flow, orders_templates_orders__incoming_order_list, delivery_templates_delivery_courier_dashboard, dashboard_templates_dashboard_ops_dashboard_courier_dispatch [INFERRED 0.85]
- **Required customer delivery address capture points** — accounts_templates_accounts_signup, customers_templates_customers__address_modal, customers_templates_customers_home, orders_templates_orders_checkout, database_er_diagram_saved_addresses [INFERRED 0.85]
- **Customer ordering flow pages** — orders_templates_orders_restaurant_list, orders_templates_orders_restaurant_menu, orders_templates_orders_my_orders [INFERRED 0.85]
- **Restaurant owner management portal** — restaurants_templates_restaurants_owner_dashboard, restaurants_templates_restaurants_menu_list, restaurants_templates_restaurants_product_form, restaurants_templates_restaurants_opening_hours_form [INFERRED 0.85]
- **Base layout composition (head, nav, form styles)** — templates_base, templates__theme_head, templates__nav_links, templates__form_styles [EXTRACTED 1.00]
- **Customer ordering flow (customer places order at restaurant with product line items)** — database_mermaid_diagram__2__customers, database_mermaid_diagram__2__orders, database_mermaid_diagram__2__order_items, database_mermaid_diagram__2__food_products, database_mermaid_diagram__2__restaurants [INFERRED 0.85]
- **Restaurant menu structure (restaurant, categories, products)** — database_mermaid_diagram__2__restaurants, database_mermaid_diagram__2__food_categories, database_mermaid_diagram__2__food_products [INFERRED 0.85]

## Communities (49 total, 25 thin omitted)

### Community 0 - "Vendored htmx Library"
Cohesion: 0.08
Nodes (105): A(), Ae(), an(), at(), B(), Be(), bn(), bt() (+97 more)

### Community 1 - "Courier Delivery Views & URLs"
Cohesion: 0.05
Nodes (24): advance_delivery(), claim_order(), courier_dashboard(), _own_courier_profile(), Cart, CartRestaurantConflict, cart(), CheckoutForm (+16 more)

### Community 2 - "Project Settings & Entrypoints"
Cohesion: 0.07
Nodes (8): main(), all_keys(), Command, dish_image_key(), fetch(), main(), save_font_faces(), used_icons()

### Community 3 - "Migrations & Delivery Zones"
Cohesion: 0.07
Nodes (16): Migration, Migration, Migration, DeliveryZone, Meta, hub(), Command, Migration (+8 more)

### Community 4 - "Auth, Profile & Ops Templates"
Cohesion: 0.09
Nodes (38): login.html (Log In page), signup.html (Sign Up page), Signup role toggle (show customer address fields when role=CUSTOMER), _address_modal.html (required delivery address prompt), home.html (Customer Profile & address book), ops_dashboard.html (Operations Control Center), Customer Support Triage (complaint status updates), Active Orders & Courier Dispatch (assign_courier) (+30 more)

### Community 5 - "Role-Based Navigation"
Cohesion: 0.08
Nodes (19): navigation(), SignUpForm, Meta, account_url(), _link(), mark_active(), nav_links(), _owner_restaurant() (+11 more)

### Community 6 - "Owner Forms & Access Guard"
Cohesion: 0.11
Nodes (24): owner_required(), _category_name_taken(), CategoryForm, Meta, FoodProductForm, Meta, OpeningHoursForm, category_icon() (+16 more)

### Community 7 - "Customer Ordering Pages"
Cohesion: 0.07
Nodes (30): my_orders.html (My Orders page), Live Order Progress Tracker, Pay-the-Courier on Delivery, restaurant_list.html (Restaurants browse page), Live Filter Restaurant Search, restaurant_menu.html (Customer restaurant menu), activate(), Sticky Category Tabs Scrollspy (IntersectionObserver) (+22 more)

### Community 8 - "Money Formatting & Order Admin"
Cohesion: 0.09
Nodes (7): CouponAdmin, OrderAdmin, OrderItemAdmin, ReviewAdmin, format_som(), som(), SomFormattingTests

### Community 9 - "User Model & Roles"
Cohesion: 0.16
Nodes (5): User, Meta, Role, Restaurant, Meta

### Community 10 - "Customer Address Prompt"
Cohesion: 0.10
Nodes (15): is_admin(), CustomerAdmin, SavedAddressAdmin, SavedAddressInline, address_prompt(), QuickAddressForm, Meta, SavedAddressForm (+7 more)

### Community 11 - "Ops Dashboard & Demo Data"
Cohesion: 0.14
Nodes (10): Command, Complaint, Meta, Status, approve_restaurant(), assign_courier(), ops_dashboard(), update_complaint() (+2 more)

### Community 12 - "Role & Address Tests"
Cohesion: 0.11
Nodes (4): CustomerAddressTests, nav_labels(), RoleAccessTests, open_all_week()

### Community 13 - "Menu Admin"
Cohesion: 0.15
Nodes (4): FoodCategoryAdmin, FoodProductAdmin, OpeningHourAdmin, RestaurantAdmin

### Community 14 - "Django App Configs"
Cohesion: 0.11
Nodes (6): AccountsConfig, CustomersConfig, DashboardConfig, DeliveryConfig, OrdersConfig, RestaurantsConfig

### Community 15 - "Cuisine Filters"
Cohesion: 0.19
Nodes (9): home(), cuisine_pills(), dish_cuisines(), _keyword_in(), _matches(), restaurant_cuisines(), CuisineFilterTests, dish() (+1 more)

### Community 17 - "Admin Inlines & Order Items"
Cohesion: 0.18
Nodes (5): OrderItemInline, OrderItem, Meta, FoodCategoryInline, OpeningHourInline

### Community 18 - "Ops & Opening Hour Tests"
Cohesion: 0.16
Nodes (4): OpsDashboardTests, OpeningHour, DayOfWeek, Meta

### Community 20 - "Order Model & Reviews"
Cohesion: 0.18
Nodes (3): Review, Meta, OrderModelTests

### Community 23 - "Menu Products & Cart"
Cohesion: 0.24
Nodes (5): orderable_products(), restaurant_menu(), FoodProduct, Meta, RestaurantModelTests

### Community 25 - "Tailwind Build Setup"
Cohesion: 0.22
Nodes (9): description, devDependencies, tailwindcss@3.4.19, name, private, scripts, build:css, watch:css (+1 more)

### Community 27 - "Database ER Diagram"
Cohesion: 0.62
Nodes (7): CUSTOMERS table (customer_id PK, full_name, phone, email, created_at), FreshRoute Database ER Diagram, FOOD_CATEGORIES table (category_id PK, restaurant_id FK, name), FOOD_PRODUCTS table (product_id PK, restaurant_id FK, category_id FK, name, description, price, is_available), ORDER_ITEMS table (order_item_id PK, order_id FK, product_id FK, quantity, unit_price), ORDERS table (order_id PK, customer_id FK, restaurant_id FK, order_date, status, delivery_address, payment_method, payment_status, delivery_fee), RESTAURANTS table (restaurant_id PK, name, phone, address, description, is_active)

### Community 28 - "Motion Effects (fx.js)"
Cohesion: 0.47
Nodes (3): burst(), cartTarget(), flyToCart()

### Community 31 - "FreshRoute Logo"
Cohesion: 0.60
Nodes (5): Dashed Delivery Route, Fresh Leaf, Location Pin, FreshRoute Logo Mark, Orange Gradient Rounded Tile

## Knowledge Gaps
- **18 isolated node(s):** `Signup role toggle (show customer address fields when role=CUSTOMER)`, `opening_hours table (OpeningHour)`, `reviews table (Review)`, `App Ownership (accounts, customer, restaurants, orders, delivery, dashboard)`, `incoming_orders.html (Kitchen Display, HTMX 5s polling)` (+13 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 250 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **25 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Restaurant` connect `User Model & Roles` to `Courier Delivery Views & URLs`, `Migrations & Delivery Zones`, `Role-Based Navigation`, `Owner Forms & Access Guard`, `Ops Dashboard & Demo Data`, `Role & Address Tests`, `Cuisine Filters`, `Menu Category Tests`, `Admin Inlines & Order Items`, `Ops & Opening Hour Tests`, `Order Model & Reviews`, `Checkout Flow Tests`, `Menu Seeding Command`, `Menu Products & Cart`, `Owner View Tests`?**
  _High betweenness centrality (0.056) - this node is a cross-community bridge._
- **Are the 20 inferred relationships involving `Order` (e.g. with `CustomerAddressTests` and `RoleAccessTests`) actually correct?**
  _`Order` has 20 INFERRED edges - model-reasoned connections that need verification._
- **What connects `Signup role toggle (show customer address fields when role=CUSTOMER)`, `opening_hours table (OpeningHour)`, `reviews table (Review)` to the rest of the system?**
  _18 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Vendored htmx Library` be split into smaller, more focused modules?**
  _Cohesion score 0.07996406109613657 - nodes in this community are weakly interconnected._
- **Why does `Order` connect `Courier Delivery Views & URLs` to `Migrations & Delivery Zones`, `Owner Forms & Access Guard`, `Money Formatting & Order Admin`, `User Model & Roles`, `Ops Dashboard & Demo Data`, `Role & Address Tests`, `Admin Inlines & Order Items`, `Ops & Opening Hour Tests`, `Order Model & Reviews`, `Checkout Flow Tests`?**
  _High betweenness centrality (0.055) - this node is a cross-community bridge._
- **Are the 22 inferred relationships involving `Restaurant` (e.g. with `_owner_restaurant()` and `CustomerAddressTests`) actually correct?**
  _`Restaurant` has 22 INFERRED edges - model-reasoned connections that need verification._
- **Should `Courier Delivery Views & URLs` be split into smaller, more focused modules?**
  _Cohesion score 0.0528169014084507 - nodes in this community are weakly interconnected._