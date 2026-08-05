import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/auth/token_store.dart';
import '../../../core/network/api_client.dart';
import '../models/user_profile.dart';

final accountApiProvider = Provider<AccountApi>(
  (ref) => AccountApi(ref.watch(dioProvider), ref.watch(tokenStoreProvider)),
);

final userProfileProvider =
    FutureProvider.autoDispose<UserProfile>((ref) async {
  return ref.watch(accountApiProvider).me();
});

class AccountApiException implements Exception {
  const AccountApiException(this.message);
  final String message;
}

class AccountApi {
  AccountApi(this._dio, this._tokenStore);

  final Dio _dio;
  final TokenStore _tokenStore;

  Future<UserProfile> me() async {
    try {
      final response = await _dio.get('/auth/me');
      return UserProfile.fromJson(response.data as Map<String, dynamic>);
    } on DioException catch (_) {
      throw const AccountApiException('Could not load account information.');
    }
  }

  Future<void> signOut() async {
    await _tokenStore.clear();
  }
}
