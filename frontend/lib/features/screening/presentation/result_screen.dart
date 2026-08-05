import 'package:flutter/foundation.dart' show kIsWeb;
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import '../../../core/config/app_config.dart';
import '../../../core/utils/vet_actions.dart';
import '../state/screening_flow_state.dart';

class ResultScreen extends ConsumerWidget {
  const ResultScreen({super.key});

  AppBar _appBar() {
    return AppBar(
      title: const Text('Screening result'),
      leading: Builder(
        builder: (context) => IconButton(
          icon: const Icon(Icons.arrow_back),
          onPressed: () => context.go('/screen'),
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final result = ref.watch(screeningFlowProvider).result;

    if (result == null) {
      return Scaffold(
        appBar: _appBar(),
        body: Padding(
          padding: const EdgeInsets.all(20),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              const Text('No screening result available.'),
              const Spacer(),
              FilledButton(
                onPressed: () => context.go('/screen'),
                child: const Text('Start screening'),
              ),
            ],
          ),
        ),
      );
    }

    final confidence = result.confidence == null
        ? 'Unavailable'
        : '${(result.confidence! * 100).round()}%';

    return Scaffold(
      appBar: _appBar(),
      body: Padding(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            _buildActionBanner(context, result),
            Text(result.screeningMessage,
                style: Theme.of(context).textTheme.headlineSmall),
            const SizedBox(height: 8),
            Text('Confidence: $confidence'),
            const SizedBox(height: 8),
            Align(
              alignment: Alignment.centerLeft,
              child: Chip(label: Text('Urgency: ${result.urgency}')),
            ),
            if (result.refusalReason != null) ...[
              const SizedBox(height: 12),
              Text(result.refusalReason!),
            ],
            const SizedBox(height: 20),
            Text(result.recommendation),
            const Spacer(),
            FilledButton(
              onPressed: () {
                ref.read(screeningFlowProvider.notifier).reset();
                context.go('/screen');
              },
              child: const Text('Start another screening'),
            ),
          ],
        ),
      ),
    );
  }

  static const _healthyLabels = {'healthy', 'healthy_skin', 'healthy_eye'};

  // Explicit semantic colors per urgency level — intentionally independent
  // of the app theme, since these are safety signals, not brand styling.
  _UrgencyPalette _paletteFor(String urgency) {
    switch (urgency) {
      case 'high':
        return const _UrgencyPalette(
          background: Color(0xFFFDE7E7),
          border: Color(0xFFB71C1C),
          accent: Color(0xFFB71C1C),
          icon: Icons.warning_rounded,
          title: 'This may need urgent attention',
          message:
              'PetScan AI is not a diagnosis. Please contact a veterinarian as soon as possible.',
        );
      case 'moderate':
        return const _UrgencyPalette(
          background: Color(0xFFFFF3E0),
          border: Color(0xFFE65100),
          accent: Color(0xFFE65100),
          icon: Icons.info_outline,
          title: 'Worth a vet visit',
          message:
              'PetScan AI is not a diagnosis. Consider booking a veterinary appointment, especially if signs persist or worsen.',
        );
      default: // 'low' — shouldn't normally occur for a non-healthy result, kept as a safe fallback
        return const _UrgencyPalette(
          background: Color(0xFFE8F5E9),
          border: Color(0xFF2E7D32),
          accent: Color(0xFF2E7D32),
          icon: Icons.visibility_outlined,
          title: 'Keep an eye on it',
          message:
              'PetScan AI is not a diagnosis. Continue monitoring and contact a veterinarian if you remain concerned.',
        );
    }
  }

  Widget _buildActionBanner(BuildContext context, dynamic result) {
    final isHealthy = _healthyLabels.contains(result.predictedLabel);
    if (isHealthy) return const SizedBox.shrink();

    final palette = _paletteFor(result.urgency as String);

    return Container(
      margin: const EdgeInsets.only(bottom: 20),
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: palette.background,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: palette.border, width: 1.5),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Row(
            children: [
              Icon(palette.icon, color: palette.accent, size: 28),
              const SizedBox(width: 10),
              Expanded(
                child: Text(
                  palette.title,
                  style: Theme.of(context).textTheme.titleMedium?.copyWith(
                        color: palette.accent,
                        fontWeight: FontWeight.w700,
                      ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 8),
          Text(palette.message, style: Theme.of(context).textTheme.bodyMedium),
          const SizedBox(height: 14),
          FilledButton.icon(
            style: FilledButton.styleFrom(backgroundColor: palette.accent),
            onPressed: () async {
              final launched = await VetActions.openNearbyVetSearch();
              if (!launched && context.mounted) {
                ScaffoldMessenger.of(context).showSnackBar(
                    const SnackBar(content: Text('Could not open maps.')));
              }
            },
            icon: const Icon(Icons.location_on_outlined),
            label: const Text('Find nearby vet'),
          ),
          const SizedBox(height: 8),
          OutlinedButton.icon(
            style: OutlinedButton.styleFrom(
              foregroundColor: palette.accent,
              side: BorderSide(color: palette.accent),
            ),
            onPressed: () async {
              final succeeded =
                  await VetActions.callEmergencyVet(AppConfig.emergencyVetPhone);
              if (!context.mounted) return;
              if (kIsWeb && succeeded) {
                ScaffoldMessenger.of(context).showSnackBar(const SnackBar(
                    content: Text('Number copied to clipboard.')));
              } else if (!succeeded) {
                ScaffoldMessenger.of(context).showSnackBar(
                    const SnackBar(content: Text('Could not start a call.')));
              }
            },
            icon: const Icon(Icons.phone_outlined),
            label: Text('Emergency vet line: ${AppConfig.emergencyVetPhone}'),
          ),
        ],
      ),
    );
  }
}

class _UrgencyPalette {
  final Color background;
  final Color border;
  final Color accent;
  final IconData icon;
  final String title;
  final String message;

  const _UrgencyPalette({
    required this.background,
    required this.border,
    required this.accent,
    required this.icon,
    required this.title,
    required this.message,
  });
}