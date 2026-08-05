import 'package:flutter_secure_storage/flutter_secure_storage.dart';

import 'secure_token_storage.dart';

/// Web: flutter_secure_storage's web backend encrypts values with the
/// browser's Web Crypto API before writing them into localStorage. That's
/// meaningfully better than storing a raw JWT in plain localStorage, but it
/// is NOT equivalent to mobile's hardware-backed storage — anything that
/// can execute JS on the page (e.g. an XSS bug) can still reach it via the
/// same browser APIs. Treat this as "reasonable for an MVP," not solved.
///
/// If this ever needs hardening, the real fix is backend-side (httpOnly
/// cookies instead of a client-readable token) — and because this file is
/// the only thing the rest of the app talks to, that change would happen
/// here without touching mobile or any calling code.
SecureTokenStorage createSecureTokenStorage() => _WebSecureTokenStorage();

class _WebSecureTokenStorage implements SecureTokenStorage {
  final FlutterSecureStorage _storage = const FlutterSecureStorage();

  @override
  Future<void> write({required String key, required String value}) =>
      _storage.write(key: key, value: value);

  @override
  Future<String?> read({required String key}) => _storage.read(key: key);

  @override
  Future<void> delete({required String key}) => _storage.delete(key: key);

  @override
  Future<void> deleteAll() => _storage.deleteAll();
}