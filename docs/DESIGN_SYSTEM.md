# FasalRakshak interface

The workspace uses the same navigation and API contracts on desktop and mobile. The farm and cycle selectors live in the top bar. Open the bell for dated alerts, select a dashboard tile for the corresponding workflow, and use the activity list to reach Manage.

## Shared files

- frontend/system.css defines the palette, spacing, radius, blur, shadows, transition duration, typography, focus treatment, buttons, forms, select menus, dialog and feedback states. Use the root variables for new surfaces.
- frontend/style.css composes the shell, panorama, metrics, calendars, charts, table scroll regions and responsive layout. Use article for a content surface, .row for a wrapping heading and action, .tile for an icon and .track for a bounded fraction.
- frontend/glass.tsx exports Modal, Weather, Spending and RainChart. It only receives existing values and callbacks. frontend/forms.tsx groups related controls with fieldsets and preserves submitted names and units.
- The locally bundled terraces.png is an AI-generated decorative landscape. It does not depict a specific farm or serve as satellite evidence. Manrope and Lucide are local dependencies.

## Interaction and accessibility

Use native controls with visible labels. Keep icon-only button names explicit. Dialogs use the browser modal focus boundary and support Escape. The mobile menu makes the main content inert. At 900 px and below navigation collapses. At 680 px and below the selectors move to a second row. Native select popups are used when customizable select styling is unsupported or space is limited.

Hover or focus an expense category to inspect its amount and share. Click or tap to pin the category and repeat to clear. The legend supplies text equivalents. The rainfall chart accepts pointer movement, touch dragging and arrow keys. Absent annual totals show as missing. Cards use dark text over pale glass and brighter text over shaded imagery. Reduced motion disables transitions and entrance animation. Increased contrast or reduced transparency requests use opaque light panels where supported.

Run run_tests.bat after presentation changes. The browser suite captures pages in reference using a temporary database. Keep those test images out of production data.
