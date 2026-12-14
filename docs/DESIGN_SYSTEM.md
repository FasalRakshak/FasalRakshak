# FasalRakshak interface

The workspace uses the same navigation and API contracts on desktop and mobile. The farm and cycle selectors live in the top bar. Open the bell for dated alerts, select a dashboard tile for the corresponding workflow, and use the activity list to reach Manage.

## Shared files

- frontend/system.css defines the palette, spacing, radius, blur, shadows, transition duration, typography, focus treatment, buttons, forms, select menus, dialog and feedback states. Use the root variables for new surfaces.
- frontend/style.css composes the shell, panorama, metrics, calendars, charts, table scroll regions and responsive layout. Use article for a content surface, .row for a wrapping heading and action, .tile for an icon and .track for a bounded fraction.
- frontend/glass.tsx exports Modal, Weather, Spending and RainChart. It only receives existing values and callbacks. frontend/forms.tsx groups related controls with fieldsets and preserves submitted names and units.
- The locally bundled valley.jpg is a 1586 × 992 AI-generated decorative landscape. It does not depict a specific farm or serve as satellite evidence. Manrope and Lucide are local dependencies.

## Interaction and accessibility

Use native controls with visible labels. Keep icon-only button names explicit. Dialogs use the browser modal focus boundary and support Escape. The mobile menu makes the main content inert. At 900 px and below navigation collapses. At 680 px and below the selectors move to a second row. Native select popups are used when customizable select styling is unsupported or space is limited.

Hover or focus an expense category to inspect its amount and share. Click or tap to pin the category and repeat to clear. The legend supplies text equivalents. The rainfall chart accepts pointer movement, touch dragging and arrow keys. Absent annual totals show as missing. Cards use bright text over a locally dimmed backdrop. The open farm title and page headings use a localized shadow to maintain legibility over the sunlit landscape. Reduced motion disables transitions and entrance animation. Increased contrast or reduced transparency requests use opaque light panels where supported.

Run run_tests.bat after presentation changes. The browser suite captures viewport and scrolled views in reference using a temporary database. Keep those test images out of production data.

## Liquid glass materials

The full-viewport photograph is fixed behind the workspace. A low-opacity lighting layer adds teal and emerald shadows around the edges and preserves the warm sunlight in the center. The farm introduction is open to the scene. Keep photographs out of nested panels so each surface samples the same landscape.

- Primary sheets use a 24% dark emerald base with 26 px of blur and 160% saturation. Navigation uses a deeper tint. The weather panel and metric buttons have separate elevation and blur settings. The modal uses 36 px of blur with extra shading. Mobile panels use 24 px.
- In system.css, --shine creates a diagonal reflection. --edge and the masked perimeter simulate light bending at a polished rim. --shadow and --raised separate elevation levels. These are CSS approximations of refraction.
- Use --control and --stroke for inset controls and --jade for important actions. Chart arcs and matrix cells use brighter colors for the dark material. Always pair color with a label or value.
- Nested controls reuse the parent frost. No animation loop, live image processing, external background request or moving blur is needed. Motion settings disable hover transforms and transitions. The native select menu appearance depends on browser support. Reduced transparency and unsupported blur fall back to solid or nearly opaque dark surfaces.
