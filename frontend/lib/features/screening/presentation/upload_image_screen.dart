import 'package:flutter/material.dart';
import 'package:flutter/foundation.dart' show compute;
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:image_picker/image_picker.dart';

import '../../../core/media/image_quality_checker.dart';
import '../../../core/theme/auth_visuals.dart';
import '../../pets/presentation/pet_picker_sheet.dart';
import '../state/screening_flow_state.dart';

class UploadImageScreen extends ConsumerStatefulWidget {
  const UploadImageScreen({super.key});

  @override
  ConsumerState<UploadImageScreen> createState() => _UploadImageScreenState();
}

class _UploadImageScreenState extends ConsumerState<UploadImageScreen> {
  bool checkingQuality = false;

  Future<void> _pickImage(ImageSource source) async {
    final picked =
        await ImagePicker().pickImage(source: source, imageQuality: 92);
    if (picked == null) return;

    setState(() => checkingQuality = true);
    final bytes = await picked.readAsBytes();
    final result = await compute(analyzeImageQuality, bytes);
    if (!mounted) return;
    setState(() => checkingQuality = false);

    if (!result.passed) {
      _showQualityIssues(result.issues, source);
      return;
    }

    await ref.read(screeningFlowProvider.notifier).addImage(picked);
  }

  void _showQualityIssues(List<String> issues, ImageSource source) {
    showDialog(
      context: context,
      builder: (_) => AlertDialog(
        title: const Text('Photo needs improvement'),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: issues
              .map((i) => Padding(
                    padding: const EdgeInsets.only(bottom: 6),
                    child: Text('• $i'),
                  ))
              .toList(),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(),
            child: const Text('Cancel'),
          ),
          FilledButton(
            onPressed: () {
              Navigator.of(context).pop();
              _pickImage(source);
            },
            child: const Text('Retake'),
          ),
        ],
      ),
    );
  }

  InputDecoration _dropdownDecoration(String label) {
    return InputDecoration(
      labelText: label,
      filled: true,
      fillColor: AuthColors.pillFill.withValues(alpha: 0.15),
      contentPadding: const EdgeInsets.symmetric(horizontal: 18, vertical: 14),
      border: OutlineInputBorder(
        borderRadius: BorderRadius.circular(30),
        borderSide: BorderSide(color: AuthColors.darkGreen.withValues(alpha: 0.4)),
      ),
      enabledBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(30),
        borderSide: BorderSide(color: AuthColors.darkGreen.withValues(alpha: 0.4)),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final screening = ref.watch(screeningFlowProvider);
    final controller = ref.read(screeningFlowProvider.notifier);

    return Scaffold(
      appBar: AppBar(title: const Text('New screening')),
      body: Padding(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            DropdownButtonFormField<String>(
              initialValue: screening.species,
              decoration: _dropdownDecoration('Pet type'),
              items: const [
                DropdownMenuItem(value: 'cat', child: Text('Cat')),
                DropdownMenuItem(value: 'dog', child: Text('Dog')),
              ],
              onChanged: (value) {
                if (value != null) controller.updateSpecies(value);
              },
            ),
            const SizedBox(height: 12),
            DropdownButtonFormField<String>(
              initialValue: screening.bodyArea,
              decoration: _dropdownDecoration('Area of concern'),
              items: const [
                DropdownMenuItem(value: 'skin', child: Text('Skin')),
                DropdownMenuItem(value: 'eye', child: Text('Eye')),
              ],
              onChanged: (value) {
                if (value != null) controller.updateBodyArea(value);
              },
            ),
            const SizedBox(height: 16),
            InkWell(
              borderRadius: BorderRadius.circular(30),
              onTap: () async {
                final pet = await showPetPickerSheet(context);
                if (pet != null) {
                  controller.selectPet(pet.id, pet.name);
                }
              },
              child: Container(
                padding: const EdgeInsets.symmetric(vertical: 14, horizontal: 18),
                decoration: BoxDecoration(
                  color: AuthColors.pillFill.withValues(alpha: 0.15),
                  border: Border.all(color: AuthColors.darkGreen.withValues(alpha: 0.4)),
                  borderRadius: BorderRadius.circular(30),
                ),
                child: Row(
                  children: [
                    const Icon(Icons.pets, size: 20),
                    const SizedBox(width: 10),
                    Expanded(
                      child: Text(
                          screening.selectedPetName ?? 'No pet selected (optional)'),
                    ),
                    if (screening.selectedPetId != null)
                      GestureDetector(
                        onTap: controller.clearPet,
                        child: const Icon(Icons.close, size: 18),
                      )
                    else
                      const Icon(Icons.chevron_right),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 16),
            Text(
              screening.hasEnoughImages
                  ? '${screening.images.length}/${ScreeningFlowState.maxImages} photos — nice, that helps accuracy!'
                  : 'Add at least ${ScreeningFlowState.minImages} photos from different angles (${screening.images.length}/${ScreeningFlowState.minImages} min)',
              style: Theme.of(context).textTheme.bodySmall,
            ),
            const SizedBox(height: 8),
            Expanded(
              child: GridView.builder(
                gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
                  crossAxisCount: 3,
                  crossAxisSpacing: 8,
                  mainAxisSpacing: 8,
                ),
                itemCount: screening.previewBytesList.length +
                    (screening.atMax || checkingQuality ? 0 : 1),
                itemBuilder: (context, index) {
                  if (index < screening.previewBytesList.length) {
                    return Stack(
                      fit: StackFit.expand,
                      children: [
                        ClipRRect(
                          borderRadius: BorderRadius.circular(12),
                          child: Image.memory(
                            screening.previewBytesList[index],
                            fit: BoxFit.cover,
                          ),
                        ),
                        Positioned(
                          top: 4,
                          right: 4,
                          child: GestureDetector(
                            onTap: () => controller.removeImageAt(index),
                            child: const CircleAvatar(
                              radius: 12,
                              backgroundColor: Colors.black54,
                              child: Icon(Icons.close, size: 14, color: Colors.white),
                            ),
                          ),
                        ),
                      ],
                    );
                  }
                  return InkWell(
                    onTap: checkingQuality
                        ? null
                        : () => _pickImage(ImageSource.camera),
                    borderRadius: BorderRadius.circular(12),
                    child: DecoratedBox(
                      decoration: BoxDecoration(
                        border: Border.all(
                            color: Theme.of(context).colorScheme.outline),
                        borderRadius: BorderRadius.circular(12),
                      ),
                      child: Center(
                        child: checkingQuality
                            ? const SizedBox(
                                width: 20,
                                height: 20,
                                child: CircularProgressIndicator(strokeWidth: 2),
                              )
                            : const Icon(Icons.add_a_photo),
                      ),
                    ),
                  );
                },
              ),
            ),
            const SizedBox(height: 8),
            TextButton.icon(
              onPressed: (checkingQuality || screening.atMax)
                  ? null
                  : () => _pickImage(ImageSource.gallery),
              icon: const Icon(Icons.photo_library_outlined),
              label: const Text('Add from gallery'),
            ),
            const SizedBox(height: 8),
            FilledButton(
              onPressed:
                  screening.hasEnoughImages ? () => context.go('/symptoms') : null,
              child: const Text('Continue'),
            ),
          ],
        ),
      ),
    );
  }
}