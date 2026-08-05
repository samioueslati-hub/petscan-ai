import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/auth/token_store.dart';
import '../../../core/network/api_client.dart';

final authApiProvider = Provider<AuthApi>(
  (ref) => AuthApi(ref.watch(dioProvider), ref.watch(tokenStoreProvider)),
);

class AuthApiException implements Exception {
  AuthApiException(this.message);
  final String message;
}

class AuthApi {
  AuthApi(this._dio, this._tokenStore);

  final Dio _dio;
  final TokenStore _tokenStore;

  Future<void> register(String email, String password, String? fullName) async {
    try {
      await _dio.post(
        '/auth/register',
        data: {
          'email': email.trim(),
          'password': password,
          'full_name':
              fullName?.trim().isEmpty == true ? null : fullName?.trim(),
        },
      );
    } on DioException catch (error) {
      throw AuthApiException(
          _messageFromDio(error, fallback: 'Could not create account.'));
    }
  }

  Future<void> login(String email, String password) async {
    try {
      final response = await _dio.post(
        '/auth/login',
        data:
            FormData.fromMap({'username': email.trim(), 'password': password}),
      );
      await _tokenStore.saveToken(response.data['access_token'] as String);
    } on DioException catch (error) {
      throw AuthApiException(
          _messageFromDio(error, fallback: 'Could not sign in.'));
    }
  }

  Future<String?> forgotPassword(String email) async {
    try {
      final response = await _dio.post(
        '/auth/forgot-password',
        data: {'email': email.trim()},
      );
      return response.data['dev_reset_token'] as String?;
    } on DioException catch (error) {
      throw AuthApiException(
          _messageFromDio(error, fallback: 'Could not send reset link.'));
    }
  }

  Future<void> resetPassword(String token, String newPassword) async {
    try {
      await _dio.post(
        '/auth/reset-password',
        data: {
          'token': token,
          'new_password': newPassword,
        },
      );
    } on DioException catch (error) {
      throw AuthApiException(
          _messageFromDio(error, fallback: 'Could not reset password.'));
    }
  }

  String _messageFromDio(DioException error, {required String fallback}) {
    final statusCode = error.response?.statusCode;
    final data = error.response?.data;

    if (data is Map<String, dynamic>) {
      final structuredError = data['error'];
      if (structuredError is Map<String, dynamic> &&
          structuredError['message'] is String) {
        return structuredError['message'] as String;
      }
      if (data['detail'] is String) {
        return data['detail'] as String;
      }
    }

    if (statusCode == 409) {
      return 'This email is already registered. Try signing in instead.';
    }
    if (statusCode == 401) {
      return 'Incorrect email or password.';
    }
    if (statusCode == 400) {
      return 'This reset link is invalid or has expired.';
    }
    if (statusCode == 422) {
      return 'Please check the email and password fields.';
    }
    return fallback;
  }
}