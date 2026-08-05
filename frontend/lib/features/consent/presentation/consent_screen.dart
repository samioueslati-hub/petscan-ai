import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import '../../../core/auth/jwt_utils.dart';
import '../../../core/auth/token_store.dart';
import '../../../core/consent/consent_store.dart';
import '../../../core/theme/auth_visuals.dart';

class ConsentScreen extends ConsumerStatefulWidget {
  const ConsentScreen({super.key, this.isReview = false});

  final bool isReview;

  @override
  ConsumerState<ConsentScreen> createState() => _ConsentScreenState();
}

class _ConsentScreenState extends ConsumerState<ConsentScreen> {
  bool loading = false;

  static const _points = [
    'PetScan AI is an AI-powered pet health screening assistant.',
    'It is not a veterinary diagnosis.',
    'It may refuse uncertain or low-quality images.',
    'High-risk symptoms require contacting a veterinarian.',
    'Photos and symptoms are processed to provide screening results.',
  ];

  @override
  Widget build(BuildContext context) {
    return AuthShell(
      showLogo: !widget.isReview,
      leading: widget.isReview
          ? IconButton(
              icon: Icon(Icons.arrow_back, color: AuthColors.darkGreen),
              onPressed: () => context.pop(),
            )
          : null,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(
            'Safety Disclaimer',
            textAlign: TextAlign.center,
            style: TextStyle(
              fontSize: 28,
              fontWeight: FontWeight.w800,
              color: AuthColors.darkGreen,
            ),
          ),
          const SizedBox(height: 8),
          Text(
            'Before you continue',
            textAlign: TextAlign.center,
            style: TextStyle(
              fontSize: 15,
              color: AuthColors.darkGreen.withValues(alpha: 0.85),
            ),
          ),
          const SizedBox(height: 28),
          ..._points.map(
            (point) => Padding(
              padding: const EdgeInsets.only(bottom: 14),
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Icon(Icons.check_circle,
                      size: 20, color: AuthColors.darkGreen),
                  const SizedBox(width: 10),
                  Expanded(
                    child: Text(
                      point,
                      style: TextStyle(
                        color: AuthColors.darkGreen,
                        height: 1.3,
                      ),
                    ),
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 12),
          if (widget.isReview)
            SizedBox(
              height: 54,
              child: OutlinedButton(
                style: OutlinedButton.styleFrom(
                  foregroundColor: AuthColors.darkGreen,
                  side: BorderSide(color: AuthColors.darkGreen, width: 1.5),
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(30),
                  ),
                ),
                onPressed: () => context.pop(),
                child: const Text('Close',
                    style: TextStyle(
                        fontSize: 17, fontWeight: FontWeight.w700)),
              ),
            )
          else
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
                        setState(() => loading = true);
                         final token = await ref.read(tokenStoreProvider).readToken();
                         final userId = token != null ? extractUserIdFromToken(token) : null;
                         if (userId != null) {
                        await ref.read(consentStoreProvider).setAccepted(userId);
        }
        if (context.mounted) context.go('/screen');
      },
                child: Text(
                  loading ? 'Please wait...' : 'I Agree & Continue',
                  style: const TextStyle(
                      fontSize: 17, fontWeight: FontWeight.w700),
                ),
              ),
            ),
        ],
      ),
    );
  }
}