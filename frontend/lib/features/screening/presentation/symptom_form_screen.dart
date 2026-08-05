import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../data/screening_api.dart';
import '../state/screening_flow_state.dart';

const _durationOptions = [
  'Today',
  'A few days',
  'About a week',
  'More than a week',
  'Not sure',
];

// Phrasing deliberately matches the backend's high-risk keyword list
// (bleeding, rapidly spreading, cannot open eye, trauma, chemical) so a
// selection reliably triggers the right urgency handling — free text
// couldn't guarantee that.
const _skinSignOptions = [
  'Itching or scratching',
  'Redness',
  'Hair loss',
  'Swelling',
  'Discharge or oozing',
  'Rapidly spreading',
  'Bleeding or open wound',
  'Trauma or injury',
];

const _eyeSignOptions = [
  'Redness',
  'Discharge or tearing',
  'Cloudiness',
  'Swelling around the eye',
  'Cannot fully open the eye',
  'Bleeding or open wound',
  'Chemical exposure',
];

class SymptomFormScreen extends ConsumerStatefulWidget {
  const SymptomFormScreen({super.key});

  @override
  ConsumerState<SymptomFormScreen> createState() => _SymptomFormScreenState();
}

class _SymptomFormScreenState extends ConsumerState<SymptomFormScreen> {
  String? duration;
  final Set<String> selectedSigns = {};
  bool pain = false;
  bool appetiteChange = false;
  bool loading = false;
  String? error;

  Future<void> _openSignPicker(List<String> options) async {
    final result = await showModalBottomSheet<Set<String>>(
      context: context,
      isScrollControlled: true,
      builder: (context) {
        final temp = Set<String>.from(selectedSigns);
        return StatefulBuilder(
          builder: (context, setSheetState) => SafeArea(
            child: Padding(
              padding: const EdgeInsets.all(20),
              child: Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Text('What signs do you notice?',
                      style: Theme.of(context).textTheme.titleMedium),
                  const SizedBox(height: 4),
                  Text('Select all that apply',
                      style: Theme.of(context).textTheme.bodySmall),
                  const SizedBox(height: 12),
                  ...options.map((option) => CheckboxListTile(
                        value: temp.contains(option),
                        title: Text(option),
                        controlAffinity: ListTileControlAffinity.leading,
                        onChanged: (checked) {
                          setSheetState(() {
                            if (checked == true) {
                              temp.add(option);
                            } else {
                              temp.remove(option);
                            }
                          });
                        },
                      )),
                  const SizedBox(height: 12),
                  FilledButton(
                    onPressed: () => Navigator.of(context).pop(temp),
                    child: const Text('Done'),
                  ),
                ],
              ),
            ),
          ),
        );
      },
    );

    if (result != null) {
      setState(() {
        selectedSigns
          ..clear()
          ..addAll(result);
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final screening = ref.watch(screeningFlowProvider);
    final signOptions =
        screening.bodyArea == 'eye' ? _eyeSignOptions : _skinSignOptions;

    return Scaffold(
      appBar: AppBar(
        title: const Text('Symptoms'),
        leading: IconButton(
          icon: const Icon(Icons.arrow_back),
          onPressed: () => context.go('/screen'),
        ),
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            DropdownButtonFormField<String>(
              initialValue: duration,
              decoration: const InputDecoration(
                labelText: 'How long has this been visible?',
                border: OutlineInputBorder(),
              ),
              items: _durationOptions
                  .map((d) => DropdownMenuItem(value: d, child: Text(d)))
                  .toList(),
              onChanged: (value) => setState(() => duration = value),
            ),
            const SizedBox(height: 16),
            InkWell(
              borderRadius: BorderRadius.circular(8),
              onTap: () => _openSignPicker(signOptions),
              child: InputDecorator(
                decoration: const InputDecoration(
                  labelText: 'Visible signs',
                  border: OutlineInputBorder(),
                ),
                child: Row(
                  children: [
                    Expanded(
                      child: Text(
                        selectedSigns.isEmpty
                            ? 'Tap to select'
                            : selectedSigns.join(', '),
                        overflow: TextOverflow.ellipsis,
                      ),
                    ),
                    const Icon(Icons.arrow_drop_down),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 8),
            SwitchListTile(
              value: pain,
              onChanged: (v) => setState(() => pain = v),
              title: const Text('Pain, scratching, or rubbing'),
            ),
            SwitchListTile(
              value: appetiteChange,
              onChanged: (v) => setState(() => appetiteChange = v),
              title: const Text('Not eating or unusually tired'),
            ),
            if (error != null) ...[
              const SizedBox(height: 8),
              Text(error!,
                  style: TextStyle(color: Theme.of(context).colorScheme.error)),
            ],
            const SizedBox(height: 24),
            FilledButton(
              onPressed: loading
                  ? null
                  : () async {
                      if (!screening.hasEnoughImages) {
                        context.go('/screen');
                        return;
                      }
                      setState(() {
                        loading = true;
                        error = null;
                      });
                      try {
                        final symptoms = [
                          if (duration != null)
                            {'key': 'duration', 'value': duration!},
                          if (selectedSigns.isNotEmpty)
                            {
                              'key': 'visible_signs',
                              'value': selectedSigns.join(', '),
                            },
                          if (pain)
                            {
                              'key': 'discomfort',
                              // Includes "severe pain" verbatim so it actually
                              // matches the backend's HIGH_RISK_TERMS check —
                              // the old free-text version's phrasing never did.
                              'value': 'severe pain, scratching, or rubbing',
                            },
                          if (appetiteChange)
                            {'key': 'risk', 'value': 'not eating or unusually tired'},
                        ];

                        final result = await ref.read(screeningApiProvider).screen(
                              images: screening.images,
                              species: screening.species,
                              bodyArea: screening.bodyArea,
                              symptoms: symptoms,
                              petId: screening.selectedPetId,
                            );
                        ref.read(screeningFlowProvider.notifier).setResult(result);
                        if (context.mounted) context.go('/result');
                      } catch (_) {
                        setState(() => error =
                            'Screening request failed. Check the backend and try again.');
                      } finally {
                        if (mounted) setState(() => loading = false);
                      }
                    },
              child: Text(loading ? 'Running screening...' : 'Run screening'),
            ),
          ],
        ),
      ),
    );
  }
}