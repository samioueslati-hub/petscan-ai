import 'dart:convert';

/// Decodes the payload of a JWT without verifying its signature.
/// Safe for reading non-sensitive claims like the subject (user id) client-side —
/// the token itself is already trusted since it came from our own backend.
Map<String, dynamic>? decodeJwtPayload(String token) {
  final parts = token.split('.');
  if (parts.length != 3) return null;

  try {
    var payload = parts[1];
    payload = base64Url.normalize(payload);
    final decoded = utf8.decode(base64Url.decode(payload));
    return jsonDecode(decoded) as Map<String, dynamic>;
  } catch (_) {
    return null;
  }
}

String? extractUserIdFromToken(String token) {
  final payload = decodeJwtPayload(token);
  return payload?['sub'] as String?;
}