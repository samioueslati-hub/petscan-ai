import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../platform/secure_token_storage.dart';
import '../platform/secure_token_storage_stub.dart'
    if (dart.library.io) '../platform/secure_token_storage_mobile.dart'
    if (dart.library.html) '../platform/secure_token_storage_web.dart';

final tokenStoreProvider = Provider<TokenStore>((_) => TokenStore());

class TokenStore {
  static const _key = 'petscan_access_token';

  final SecureTokenStorage _storage = createSecureTokenStorage();

  Future<void> saveToken(String token) =>
      _storage.write(key: _key, value: token);

  Future<String?> readToken() => _storage.read(key: _key);

  Future<void> clear() => _storage.delete(key: _key);
}