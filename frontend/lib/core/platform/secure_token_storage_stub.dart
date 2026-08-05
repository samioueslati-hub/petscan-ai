import 'secure_token_storage.dart';

/// Fallback for any platform that's neither dart:io (mobile/desktop) nor
/// dart:html (web) — e.g. certain test environments. Should never actually
/// be hit in this app today, but the conditional import in token_store.dart
/// requires this file to exist so it always has something to fall back to.
SecureTokenStorage createSecureTokenStorage() => throw UnsupportedError(
    'No SecureTokenStorage implementation available for this platform.');