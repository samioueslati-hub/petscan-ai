import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/theme/auth_visuals.dart';
import '../data/pets_api.dart';
import '../models/pet.dart';

Future<Pet?> showPetPickerSheet(BuildContext context) {
  return showModalBottomSheet<Pet>(
    context: context,
    isScrollControlled: true,
    shape: const RoundedRectangleBorder(
      borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
    ),
    builder: (_) => const _PetPickerSheet(),
  );
}

class _PetPickerSheet extends ConsumerStatefulWidget {
  const _PetPickerSheet();

  @override
  ConsumerState<_PetPickerSheet> createState() => _PetPickerSheetState();
}

class _PetPickerSheetState extends ConsumerState<_PetPickerSheet> {
  bool showAddForm = false;
  final name = TextEditingController();
  final breed = TextEditingController();
  final age = TextEditingController();
  String species = 'dog';
  bool saving = false;
  String? error;

  @override
  void dispose() {
    name.dispose();
    breed.dispose();
    age.dispose();
    super.dispose();
  }

  Future<void> _savePet() async {
    if (name.text.trim().isEmpty) {
      setState(() => error = 'Name is required.');
      return;
    }
    setState(() {
      saving = true;
      error = null;
    });
    try {
      final pet = await ref.read(petsApiProvider).createPet(
            name: name.text.trim(),
            species: species,
            breed: breed.text.trim().isEmpty ? null : breed.text.trim(),
            ageYears: double.tryParse(age.text.trim()),
          );
      ref.invalidate(petsListProvider);
      if (mounted) Navigator.of(context).pop(pet);
    } catch (_) {
      setState(() => error = 'Could not add pet. Try again.');
    } finally {
      if (mounted) setState(() => saving = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final petsAsync = ref.watch(petsListProvider);

    return SafeArea(
      child: Padding(
        padding: EdgeInsets.only(
          left: 20,
          right: 20,
          top: 20,
          bottom: MediaQuery.of(context).viewInsets.bottom + 20,
        ),
        child: SingleChildScrollView(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            mainAxisSize: MainAxisSize.min,
            children: [
              Text(
                showAddForm ? 'Add a pet' : 'Select a pet',
                style: TextStyle(
                  fontSize: 20,
                  fontWeight: FontWeight.w800,
                  color: AuthColors.darkGreen,
                ),
              ),
              const SizedBox(height: 16),
              if (!showAddForm) ...[
                petsAsync.when(
                  data: (pets) {
                    if (pets.isEmpty) {
                      return Padding(
                        padding: const EdgeInsets.symmetric(vertical: 12),
                        child: Text(
                          'No pets yet — add one to keep their scan history together.',
                          style: TextStyle(
                              color: AuthColors.darkGreen.withValues(alpha: 0.85)),
                        ),
                      );
                    }
                    return Column(
                      children: pets
                          .map((pet) => ListTile(
                                contentPadding: EdgeInsets.zero,
                                leading: Icon(Icons.pets,
                                    color: AuthColors.darkGreen),
                                title: Text(pet.name),
                                subtitle: Text(
                                  [pet.species, pet.breed]
                                      .whereType<String>()
                                      .join(' • '),
                                ),
                                onTap: () => Navigator.of(context).pop(pet),
                              ))
                          .toList(),
                    );
                  },
                  loading: () => Padding(
                    padding: const EdgeInsets.symmetric(vertical: 24),
                    child: Center(
                      child: CircularProgressIndicator(
                          color: AuthColors.darkGreen),
                    ),
                  ),
                  error: (_, __) => const Padding(
                    padding: EdgeInsets.symmetric(vertical: 12),
                    child: Text('Could not load pets.'),
                  ),
                ),
                const SizedBox(height: 8),
                TextButton.icon(
                  onPressed: () => setState(() => showAddForm = true),
                  icon: Icon(Icons.add, color: AuthColors.darkGreen),
                  label: Text('Add a new pet',
                      style: TextStyle(color: AuthColors.darkGreen)),
                ),
              ] else ...[
                TextField(
                  controller: name,
                  decoration: authPillDecoration('Name'),
                ),
                const SizedBox(height: 12),
                SegmentedButton<String>(
                  style: SegmentedButton.styleFrom(
                    selectedBackgroundColor: AuthColors.pillFill,
                    selectedForegroundColor: Colors.white,
                    foregroundColor: AuthColors.darkGreen,
                    side:
                        BorderSide(color: AuthColors.darkGreen.withValues(alpha: 0.4)),
                    shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(30)),
                  ),
                  segments: const [
                    ButtonSegment(value: 'cat', label: Text('Cat')),
                    ButtonSegment(value: 'dog', label: Text('Dog')),
                  ],
                  selected: {species},
                  onSelectionChanged: (value) =>
                      setState(() => species = value.first),
                ),
                const SizedBox(height: 12),
                TextField(
                  controller: breed,
                  decoration: authPillDecoration('Breed (optional)'),
                ),
                const SizedBox(height: 12),
                TextField(
                  controller: age,
                  keyboardType:
                      const TextInputType.numberWithOptions(decimal: true),
                  decoration: authPillDecoration('Age in years (optional)'),
                ),
                if (error != null) ...[
                  const SizedBox(height: 10),
                  Text(error!,
                      style:
                          TextStyle(color: Theme.of(context).colorScheme.error)),
                ],
                const SizedBox(height: 16),
                SizedBox(
                  height: 52,
                  child: FilledButton(
                    style: FilledButton.styleFrom(
                      backgroundColor: AuthColors.darkGreen,
                      shape: RoundedRectangleBorder(
                          borderRadius: BorderRadius.circular(30)),
                    ),
                    onPressed: saving ? null : _savePet,
                    child: Text(saving ? 'Saving...' : 'Save pet',
                        style: const TextStyle(fontWeight: FontWeight.w700)),
                  ),
                ),
                const SizedBox(height: 8),
                TextButton(
                  onPressed: () => setState(() => showAddForm = false),
                  child: Text('Back to list',
                      style: TextStyle(color: AuthColors.darkGreen)),
                ),
              ],
            ],
          ),
        ),
      ),
    );
  }
}