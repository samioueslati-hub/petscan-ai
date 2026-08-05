import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../core/theme/auth_visuals.dart';
import '../data/auth_api.dart';

class ForgotPasswordScreen extends ConsumerStatefulWidget {
  const ForgotPasswordScreen({super.key});

  @override
  ConsumerState<ForgotPasswordScreen> createState() =>
      _ForgotPasswordScreenState();
}

class _ForgotPasswordScreenState extends ConsumerState<ForgotPasswordScreen> {
  final email = TextEditingController();
  bool loading = false;
  String? message;
  String? devToken;

  @override
  void dispose() {
    email.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AuthShell(
      showLogo: false,
      leading: IconButton(
        icon: Icon(Icons.arrow_back, color: AuthColors.darkGreen),
        onPressed: () => context.pop(),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(
            'Reset password',
            textAlign: TextAlign.center,
            style: TextStyle(
              fontSize: 28,
              fontWeight: FontWeight.w800,
              color: AuthColors.darkGreen,
            ),
          ),
          const SizedBox(height: 8),
          Text(
            'Enter your email and we\'ll send you a reset link.',
            textAlign: TextAlign.center,
            style: TextStyle(color: AuthColors.darkGreen.withValues(alpha: 0.85)),
          ),
          const SizedBox(height: 28),
          TextField(
            controller: email,
            keyboardType: TextInputType.emailAddress,
            textAlign: TextAlign.center,
            decoration: authPillDecoration('Email'),
          ),
          if (message != null) ...[
            const SizedBox(height: 16),
            Text(
              message!,
              textAlign: TextAlign.center,
              style: TextStyle(color: AuthColors.darkGreen),
            ),
          ],
          if (devToken != null) ...[
            const SizedBox(height: 12),
            Container(
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: Colors.white,
                borderRadius: BorderRadius.circular(12),
              ),
              child: Column(
                children: [
                  const Text(
                    'DEV MODE — reset token (would normally be emailed):',
                    style: TextStyle(fontSize: 11, color: Colors.black54),
                  ),
                  const SizedBox(height: 4),
                  SelectableText(devToken!, style: const TextStyle(fontSize: 12)),
                  const SizedBox(height: 8),
                  TextButton(
                    onPressed: () =>
                        context.push('/reset-password?token=$devToken'),
                    child: const Text('Use this token now'),
                  ),
                ],
              ),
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
                        message = null;
                        devToken = null;
                      });
                      try {
                        final token = await ref
                            .read(authApiProvider)
                            .forgotPassword(email.text.trim());
                        setState(() {
                          message =
                              'If that email is registered, a reset link has been sent.';
                          devToken = token;
                        });
                      } catch (_) {
                        setState(() => message = 'Something went wrong. Try again.');
                      } finally {
                        if (mounted) setState(() => loading = false);
                      }
                    },
              child: Text(
                loading ? 'Sending...' : 'Send reset link',
                style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w700),
              ),
            ),
          ),
        ],
      ),
    );
  }
}