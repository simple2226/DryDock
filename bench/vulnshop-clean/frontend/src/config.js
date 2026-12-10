// Build-time settings. Create React App inlines every REACT_APP_* value into the bundle, so only
// public values belong here. Payment and assistant keys stay on the server.
export const SUPPORT_EMAIL = process.env.REACT_APP_SUPPORT_EMAIL || "support@vulnshop.example";
