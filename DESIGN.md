# Career Portal UI

Use the account and student profile pages as examples for new screens. Keep pages focused on the next action: complete a profile, find a listing, or review an application.

- **Layout:** Use the compact portal header, a clear page title, and one primary action per form. Reserve the campus photo for login and registration. Keep the dark overlay and blue tint so the text stays readable.
- **Shared styles:** `src/static/css/portal.css` defines Manrope, the navy and blue palette, spacing for controls, and focus states. Load it in the layout, then load one stylesheet for each module’s own layout. See `auth.css` and `profile.css`.
- **Forms:** Group a label, control, hint, and error with `.field`. Use `.field-control` for inputs and textareas. Link hints and field errors with `aria-describedby` and mark invalid controls with `aria-invalid`. Keep entered values after validation errors, except passwords.
- **Actions and feedback:** Use `.button` for the main action and `.button.button-secondary` for supporting actions. Use `.portal-panel` for a related section and `.notice` or `.notice.notice-error` for feedback. Include text that explains what happened.
- **Screen sizes:** Let the navigation wrap and let forms stack. Check keyboard focus, error states, and horizontal overflow at 360 px and desktop widths.

The current markup examples are in `src/templates/auth/layout.html` and `src/templates/profile/profile.html`.
