import 'package:flutter_secure_storage/flutter_secure_storage.dart';

import 'secure_token_storage.dart';

/// Mobile: backed by the OS keychain (iOS) / keystore (Android) via
/// flutter_secure_storage. This is genuine hardware-backed secure storage.
SecureTokenStorage createSecureTokenStorage() => _MobileSecureTokenStorage();

class _MobileSecureTokenStorage implements SecureTokenStorage {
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