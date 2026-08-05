/// Platform-agnostic contract for storing sensitive strings (access/refresh
/// tokens). Implementations live in secure_token_storage_mobile.dart and
/// secure_token_storage_web.dart — see those files for what each actually
/// does under the hood and what security properties they do/don't have.
abstract class SecureTokenStorage {
  Future<void> write({required String key, required String value});
  Future<String?> read({required String key});
  Future<void> delete({required String key});
  Future<void> deleteAll();
}