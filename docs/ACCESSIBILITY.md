# Accessibility

RuleForge was designed to support keyboard and assistive-technology users instead of treating accessibility as a final visual check.

Implemented features:

- skip link to the main content;
- semantic `main`, `nav`, headings, forms, buttons, and native dialogs;
- visible `:focus-visible` indicators;
- keyboard-operable project cards and navigation;
- labels for form fields and builder controls;
- polite live regions for save status and notifications;
- strong contrast in light and dark themes;
- responsive layouts at mobile widths;
- `prefers-reduced-motion` support;
- form-based rule editing as an accessible alternative to a canvas-only editor.

Before submission, perform a manual keyboard pass and run an automated browser audit such as axe or Lighthouse against the deployed URL.
