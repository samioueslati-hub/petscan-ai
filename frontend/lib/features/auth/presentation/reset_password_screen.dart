import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../core/theme/auth_visuals.dart';
import '../data/auth_api.dart';

class ResetPasswordScreen extends ConsumerStatefulWidget {
  const ResetPasswordScreen({super.key, required this.token});

  final String token;

  @override
  ConsumerState<ResetPasswordScreen> createState() =>
      _ResetPasswordScreenState();
}

class _ResetPasswordScreenState extends ConsumerState<ResetPasswordScreen> {
  final newPassword = TextEditingController();
  bool loading = false;
  String? error;

  @override
  void dispose() {
    newPassword.dispose();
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
            'Set new password',
            textAlign: TextAlign.center,
            style: TextStyle(
              fontSize: 28,
              fontWeight: FontWeight.w800,
              color: AuthColors.darkGreen,
            ),
          ),
          const SizedBox(height: 28),
          TextField(
            controller: newPassword,
            obscureText: true,
            textAlign: TextAlign.center,
            decoration: authPillDecoration('New password'),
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
                            .resetPassword(widget.token, newPassword.text);
                        if (context.mounted) context.go('/login');
                      } catch (_) {
                        setState(() => error =
                            'Reset failed. The link may have expired — request a new one.');
                      } finally {
                        if (mounted) setState(() => loading = false);
                      }
                    },
              child: Text(
                loading ? 'Updating...' : 'Update password',
                style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w700),
              ),
            ),
          ),
        ],
      ),
    );
  }
}