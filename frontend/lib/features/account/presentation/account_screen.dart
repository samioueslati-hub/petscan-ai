import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../history/data/history_api.dart';
import '../../screening/state/screening_flow_state.dart';
import '../data/account_api.dart';
import '../models/user_profile.dart';

class AccountScreen extends ConsumerWidget {
  const AccountScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final profile = ref.watch(userProfileProvider);

    return Scaffold(
      appBar: AppBar(title: const Text('Account')),
      body: profile.when(
        data: (user) => _AccountContent(user: user),
        error: (_, __) =>
            _AccountError(onRetry: () => ref.invalidate(userProfileProvider)),
        loading: () => const Center(child: CircularProgressIndicator()),
      ),
    );
  }
}

class _AccountContent extends ConsumerWidget {
  const _AccountContent({required this.user});

  final UserProfile user;

  Future<void> _showClearHistoryDialog(BuildContext context, WidgetRef ref) async {
    bool keepForTraining = false;

    final confirmed = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => StatefulBuilder(
        builder: (dialogContext, setDialogState) => AlertDialog(
          title: const Text('Clear scan history?'),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text('This removes your scan history from your account. Are you sure?'),
              const SizedBox(height: 16),
              CheckboxListTile(
                contentPadding: EdgeInsets.zero,
                value: keepForTraining,
                onChanged: (value) =>
                    setDialogState(() => keepForTraining = value ?? false),
                title: const Text(
                  'Allow PetScan AI to keep my scan photos to help improve future accuracy',
                  style: TextStyle(fontSize: 13),
                ),
                controlAffinity: ListTileControlAffinity.leading,
              ),
            ],
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.of(dialogContext).pop(false),
              child: const Text('Cancel'),
            ),
            FilledButton(
              onPressed: () => Navigator.of(dialogContext).pop(true),
              child: const Text('Clear history'),
            ),
          ],
        ),
      ),
    );

    if (confirmed != true || !context.mounted) return;

    try {
      await ref.read(historyApiProvider).clearHistory(keepForTraining: keepForTraining);
      if (context.mounted) {
        ScaffoldMessenger.of(context)
            .showSnackBar(const SnackBar(content: Text('Scan history cleared.')));
      }
    } catch (_) {
      if (context.mounted) {
        ScaffoldMessenger.of(context)
            .showSnackBar(const SnackBar(content: Text('Failed to clear history. Try again.')));
      }
    }
  }

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final displayName =
        user.fullName == null || user.fullName!.isEmpty ? 'Pet owner' : user.fullName!;

    return Padding(
      padding: const EdgeInsets.all(20),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(displayName, style: Theme.of(context).textTheme.headlineSmall),
          const SizedBox(height: 4),
          Text(user.email, style: Theme.of(context).textTheme.bodyLarge),
          const SizedBox(height: 24),
          const ListTile(
            contentPadding: EdgeInsets.zero,
            leading: Icon(Icons.health_and_safety_outlined),
            title: Text('AI-powered pet health screening assistant'),
            subtitle: Text('PetScan AI does not provide veterinary diagnosis.'),
          ),
          ListTile(
            contentPadding: EdgeInsets.zero,
            leading: const Icon(Icons.description_outlined),
            title: const Text('Review safety disclaimer'),
            trailing: const Icon(Icons.chevron_right),
            onTap: () => context.push('/consent?review=true'),
          ),
          const SizedBox(height: 8),
          OutlinedButton.icon(
            onPressed: () => _showClearHistoryDialog(context, ref),
            icon: const Icon(Icons.delete_outline),
            label: const Text('Clear scan history'),
          ),
          const Spacer(),
          OutlinedButton.icon(
            onPressed: () async {
              await ref.read(accountApiProvider).signOut();
              ref.read(screeningFlowProvider.notifier).reset();
              ref.invalidate(userProfileProvider);
              if (context.mounted) {
                context.go('/login');
              }
            },
            icon: const Icon(Icons.logout),
            label: const Text('Sign out'),
          ),
        ],
      ),
    );
  }
}

class _AccountError extends StatelessWidget {
  const _AccountError({required this.onRetry});

  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            const Text('Could not load account information.'),
            const SizedBox(height: 12),
            FilledButton(onPressed: onRetry, child: const Text('Try again')),
          ],
        ),
      ),
    );
  }
}