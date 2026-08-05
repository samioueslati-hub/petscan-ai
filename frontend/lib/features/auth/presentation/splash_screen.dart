import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../core/auth/jwt_utils.dart';
import '../../../core/auth/token_store.dart';
import '../../../core/consent/consent_store.dart';

class SplashScreen extends ConsumerStatefulWidget {
  const SplashScreen({super.key});

  @override
  ConsumerState<SplashScreen> createState() => _SplashScreenState();
}

class _SplashScreenState extends ConsumerState<SplashScreen> {
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) => _resolveStartRoute());
  }

  Future<void> _resolveStartRoute() async {
    final tokenStore = ref.read(tokenStoreProvider);
    final token = await tokenStore.readToken();

    if (token == null) {
      if (mounted) context.go('/login');
      return;
    }

    final payload = decodeJwtPayload(token);
    final expClaim = payload?['exp'];
    final expiresAt = expClaim is int
        ? DateTime.fromMillisecondsSinceEpoch(expClaim * 1000)
        : null;

    final isExpired =
        expiresAt == null || expiresAt.isBefore(DateTime.now());

    if (isExpired) {
      await tokenStore.clear();
      if (mounted) context.go('/login');
      return;
    }

    final userId = payload?['sub'] as String?;
    if (userId == null) {
      await tokenStore.clear();
      if (mounted) context.go('/login');
      return;
    }

    final accepted =
        await ref.read(consentStoreProvider).hasAcceptedCurrentVersion(userId);

    if (!mounted) return;
    context.go(accepted ? '/screen' : '/consent');
  }

  @override
  Widget build(BuildContext context) {
    return const Scaffold(
      body: Center(child: CircularProgressIndicator()),
    );
  }
}