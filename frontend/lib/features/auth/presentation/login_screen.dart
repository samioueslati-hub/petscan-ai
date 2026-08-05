import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import '../../../core/consent/consent_store.dart';
import '../../../core/theme/auth_visuals.dart';
import '../data/auth_api.dart';
import '../../../core/auth/jwt_utils.dart';
import '../../../core/auth/token_store.dart';
class LoginScreen extends ConsumerStatefulWidget {
  const LoginScreen({super.key});

  @override
  ConsumerState<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends ConsumerState<LoginScreen> {
  final email = TextEditingController();
  final password = TextEditingController();
  bool loading = false;
  String? error;

  @override
  void dispose() {
    email.dispose();
    password.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AuthShell(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(
            'Login',
            textAlign: TextAlign.center,
            style: TextStyle(
              fontSize: 34,
              fontWeight: FontWeight.w800,
              color: AuthColors.darkGreen,
            ),
          ),
          const SizedBox(height: 6),
          Text(
            'Sign in to continue',
            textAlign: TextAlign.center,
            style: TextStyle(
              fontSize: 15,
              color: AuthColors.darkGreen.withValues(alpha: 0.85),
            ),
          ),
          const SizedBox(height: 32),
          TextField(
            controller: email,
            keyboardType: TextInputType.emailAddress,
            textAlign: TextAlign.center,
            decoration: authPillDecoration('Email'),
          ),
          const SizedBox(height: 16),
          TextField(
            controller: password,
            obscureText: true,
            textAlign: TextAlign.center,
            decoration: authPillDecoration('Password'),
          ),
          if (error != null) ...[
            const SizedBox(height: 14),
            Text(
              error!,
              textAlign: TextAlign.center,
              style: TextStyle(color: Theme.of(context).colorScheme.error),
            ),
          ],
          const SizedBox(height: 24),
          SizedBox(
            height: 54,
            child: FilledButton(
              style: FilledButton.styleFrom(
                backgroundColor: AuthColors.darkGreen,
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(30),
                ),
              ),
              onPressed: loading
                  ? null
                  : () async {
                      setState(() {
                        loading = true;
                        error = null;
                      });
                      try {
                        await ref
    .read(authApiProvider)
    .login(email.text, password.text);
if (!context.mounted) return;

final token = await ref.read(tokenStoreProvider).readToken();
final userId = token != null ? extractUserIdFromToken(token) : null;

if (userId == null) {
  context.go('/consent'); // safest fallback if we somehow can't identify the user
  return;
}

final accepted =
    await ref.read(consentStoreProvider).hasAcceptedCurrentVersion(userId);
context.go(accepted ? '/screen' : '/consent');
                      } on AuthApiException catch (exception) {
                        setState(() => error = exception.message);
                      } finally {
                        if (mounted) setState(() => loading = false);
                      }
                    },
              child: Text(
                loading ? 'Signing in...' : 'Log In',
                style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w700),
              ),
            ),
          ),
          const SizedBox(height: 20),
          Center(
            child: TextButton(
              onPressed: () => context.go('/register'),
              child: Text(
                'Create account',
                style: TextStyle(
                  color: AuthColors.darkGreen,
                  fontWeight: FontWeight.w700,
                ),
              ),
            ),
          ),
          Center(
            child: TextButton(
              onPressed: () => context.push('/forgot-password'),
              child: Text(
                'Forgot Password?',
                style: TextStyle(
                  color: AuthColors.darkGreen,
                  fontWeight: FontWeight.w700,
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }
}