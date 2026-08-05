import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';

final consentStoreProvider = Provider<ConsentStore>((_) => ConsentStore());

class ConsentStore {
  static const currentVersion = 1;

  static const _keyPrefix = 'petscan_consent_version_';
  final FlutterSecureStorage _storage = const FlutterSecureStorage();

  Future<bool> hasAcceptedCurrentVersion(String userId) async {
    final value = await _storage.read(key: '$_keyPrefix$userId');
    final acceptedVersion = int.tryParse(value ?? '') ?? 0;
    return acceptedVersion >= currentVersion;
  }

  Future<void> setAccepted(String userId) =>
      _storage.write(key: '$_keyPrefix$userId', value: currentVersion.toString());

  Future<void> clear(String userId) => _storage.delete(key: '$_keyPrefix$userId');
}