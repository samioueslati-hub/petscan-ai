import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../data/history_api.dart';
import '../models/prediction_history_item.dart';

class HistoryScreen extends ConsumerWidget {
  const HistoryScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final history = ref.watch(predictionHistoryProvider);

    return Scaffold(
      appBar: AppBar(
        title: const Text('Prediction history'),
        actions: [
          IconButton(
            tooltip: 'Refresh',
            onPressed: () => ref.invalidate(predictionHistoryProvider),
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      body: history.when(
        data: (items) {
          if (items.isEmpty) {
            return const _EmptyHistory();
          }
          return RefreshIndicator(
            onRefresh: () async => ref.refresh(predictionHistoryProvider.future),
            child: _GroupedHistoryList(items: items),
          );
        },
        error: (_, __) =>
            _HistoryError(onRetry: () => ref.invalidate(predictionHistoryProvider)),
        loading: () => const Center(child: CircularProgressIndicator()),
      ),
    );
  }
}

class _GroupedHistoryList extends StatelessWidget {
  const _GroupedHistoryList({required this.items});

  final List<PredictionHistoryItem> items;

  static const _generalLabel = 'General scans';

  @override
  Widget build(BuildContext context) {
    final grouped = <String, List<PredictionHistoryItem>>{};
    for (final item in items) {
      final key = item.petName ?? _generalLabel;
      grouped.putIfAbsent(key, () => []).add(item);
    }

    final petNames = grouped.keys.where((k) => k != _generalLabel).toList()..sort();
    final orderedKeys = [
      ...petNames,
      if (grouped.containsKey(_generalLabel)) _generalLabel,
    ];

    return ListView(
      physics: const AlwaysScrollableScrollPhysics(),
      padding: const EdgeInsets.all(16),
      children: [
        for (final key in orderedKeys) ...[
          Padding(
            padding: const EdgeInsets.only(top: 12, bottom: 8),
            child: Row(
              children: [
                Icon(key == _generalLabel ? Icons.folder_outlined : Icons.pets,
                    size: 18),
                const SizedBox(width: 8),
                Text(key, style: Theme.of(context).textTheme.titleSmall),
              ],
            ),
          ),
          ...grouped[key]!
              .map((item) => Padding(
                    padding: const EdgeInsets.only(bottom: 4),
                    child: _HistoryTile(item: item),
                  )),
          const Divider(height: 24),
        ],
      ],
    );
  }
}

class _HistoryTile extends StatelessWidget {
  const _HistoryTile({required this.item});

  final PredictionHistoryItem item;

  @override
  Widget build(BuildContext context) {
    final colorScheme = Theme.of(context).colorScheme;
    final urgencyColor = switch (item.urgency) {
      'high' => colorScheme.error,
      'moderate' => colorScheme.tertiary,
      _ => colorScheme.primary,
    };

    return ListTile(
      contentPadding: EdgeInsets.zero,
      title: Text(item.title, maxLines: 2, overflow: TextOverflow.ellipsis),
      subtitle: Padding(
        padding: const EdgeInsets.only(top: 4),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(item.subtitle),
            const SizedBox(height: 4),
            Text(item.formattedDate, style: Theme.of(context).textTheme.bodySmall),
          ],
        ),
      ),
      trailing: Chip(
        label: Text(item.status),
        backgroundColor: Colors.transparent,
        side: BorderSide(color: urgencyColor),
        labelStyle: TextStyle(color: urgencyColor),
      ),
    );
  }
}

class _EmptyHistory extends StatelessWidget {
  const _EmptyHistory();

  @override
  Widget build(BuildContext context) {
    return const Center(
      child: Padding(
        padding: EdgeInsets.all(24),
        child: Text('No screenings yet.'),
      ),
    );
  }
}

class _HistoryError extends StatelessWidget {
  const _HistoryError({required this.onRetry});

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
            const Text('Could not load prediction history.'),
            const SizedBox(height: 12),
            FilledButton(onPressed: onRetry, child: const Text('Try again')),
          ],
        ),
      ),
    );
  }
}