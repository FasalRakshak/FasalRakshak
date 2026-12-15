# FasalRakshak interface

The workspace uses the same navigation and API contracts on desktop and mobile. The farm and cycle selectors live in the top bar. Open the bell for dated alerts, select a dashboard tile for the corresponding workflow, and use the activity list to reach Manage.

## Shared files

- frontend/system.css defines the palette, spacing, radius, blur, shadows, transition duration, typography, focus treatment, buttons, forms, select menus, dialog and feedback states. Use the root variables for new surfaces.
- frontend/style.css composes the shell, panorama, metrics, calendars, charts, table scroll regions and responsive layout. Use article for a content surface, .row for a wrapping heading and action, .tile for an icon and .track for a bounded fraction.
- frontend/glass.tsx exports Modal, Weather, Spending and RainChart. It only receives existing values and callbacks. frontend/forms.tsx groups related controls with fieldsets and preserves submitted names and units.
- The locally bundled sunset-farm.png is the supplied 1672 × 941 terrace landscape. It is decorative and does not represent a specific saved farm. Manrope and Lucide are local dependencies.

## Interaction and accessibility

Use native controls with visible labels. Keep icon-only button names explicit. Dialogs use the browser modal focus boundary and support Escape. The mobile menu makes the main content inert. Navigation labels stay on one line. Only supporting captions can wrap at word boundaries. At 900 px and below navigation collapses. At 680 px and below the selectors move to a second row. Native select popups are used when customizable select styling is unsupported or space is limited.

Hover or focus an expense category to inspect its amount and share. Click or tap to pin the category and repeat to clear. The legend supplies text equivalents. The rainfall chart accepts pointer movement, touch dragging and arrow keys. Absent annual totals show as missing. Cards use bright text over a locally dimmed backdrop. The open farm title and page headings use a localized shadow to maintain legibility over the sunlit landscape. Reduced motion disables transitions and entrance animation. Increased contrast or reduced transparency requests use opaque dark panels where supported.

Run run_tests.bat after presentation changes. The browser suite captures viewport and scrolled views in reference using a temporary database. Keep those test images out of production data.

## Liquid glass materials

The fixed background uses the original sunset farm PNG. The desktop crop raises the horizon and the portrait crop keeps the sun and tree in view. A soft shade behind the headings preserves white text over the sky. An unobstructed area beside the farm name allows the sunset to show through. Keep the photograph out of nested panels so they sample the same scene.

- In system.css, `--frost` sets 25 px blur and 125% saturation at all breakpoints. Primary sheets use a 30% blue-grey tint. The `--blur` token adds local brightness control for the panel, header, navigation and modal. The scrim has a lighter 5 px blur.
- `--shine`, `--edge` and the masked perimeter provide diagonal reflections, bright edges and a softer lower rim. `--shadow` and `--raised` separate elevations.
- `--lens` and `--bevel` provide highlights on pill buttons and circular controls. Use `--jade` for primary actions and active navigation, `--clear` for secondary actions and `--control` for inset fields. Inner controls share the parent backdrop. These are CSS approximations of polished glass.
- Saved weather opens Monitor from the first position in the overview metrics. With weather present, the layout uses four columns above 1250 px, two at intermediate widths and one at 680 px or below. Without a saved reading there are three metrics.
- Reduced motion disables animated transitions. Reduced transparency and higher contrast requests use opaque panels. Browsers without backdrop blur use a near-opaque fallback. No external image service, live filtering loop or device-specific library is required.

## Scrolling

The shared stylesheet hides scrollbar tracks while preserving native scrolling. The sidebar rim sits inside its viewport to avoid a horizontal overflow. Short screens use tighter spacing and retain vertical scrolling. Both administrative tables accept keyboard focus for arrow-key scrolling. Native system popups may have platform-specific controls.
