import 'dart:typed_data';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:image_picker/image_picker.dart';
import '../models/prediction_result.dart';

final screeningFlowProvider =
    StateNotifierProvider<ScreeningFlowController, ScreeningFlowState>(
  (ref) => ScreeningFlowController(),
);

class ScreeningFlowState {
  const ScreeningFlowState({
    this.images = const [],
    this.previewBytesList = const [],
    this.species = 'dog',
    this.bodyArea = 'skin',
    this.result,
    this.selectedPetId,
    this.selectedPetName,
  });

  final List<XFile> images;
  final List<Uint8List> previewBytesList;
  final String species;
  final String bodyArea;
  final PredictionResult? result;
  final String? selectedPetId;
  final String? selectedPetName;

  static const minImages = 3;
  static const maxImages = 5;

  bool get hasImage => images.isNotEmpty;
  bool get hasEnoughImages => images.length >= minImages;
  bool get atMax => images.length >= maxImages;

  ScreeningFlowState copyWith({
    List<XFile>? images,
    List<Uint8List>? previewBytesList,
    String? species,
    String? bodyArea,
    PredictionResult? result,
    bool clearResult = false,
    String? selectedPetId,
    String? selectedPetName,
    bool clearPet = false,
  }) {
    return ScreeningFlowState(
      images: images ?? this.images,
      previewBytesList: previewBytesList ?? this.previewBytesList,
      species: species ?? this.species,
      bodyArea: bodyArea ?? this.bodyArea,
      result: clearResult ? null : result ?? this.result,
      selectedPetId: clearPet ? null : selectedPetId ?? this.selectedPetId,
      selectedPetName:
          clearPet ? null : selectedPetName ?? this.selectedPetName,
    );
  }
}

class ScreeningFlowController extends StateNotifier<ScreeningFlowState> {
  ScreeningFlowController() : super(const ScreeningFlowState());

  void updateSpecies(String species) {
    state = state.copyWith(species: species, clearResult: true);
  }

  void updateBodyArea(String bodyArea) {
    state = state.copyWith(bodyArea: bodyArea, clearResult: true);
  }

  void selectPet(String id, String name) {
    state = state.copyWith(selectedPetId: id, selectedPetName: name);
  }

  void clearPet() {
    state = state.copyWith(clearPet: true);
  }

  Future<void> addImage(XFile image) async {
    if (state.atMax) return;
    final bytes = await image.readAsBytes();
    state = state.copyWith(
      images: [...state.images, image],
      previewBytesList: [...state.previewBytesList, bytes],
      clearResult: true,
    );
  }

  void removeImageAt(int index) {
    final images = [...state.images]..removeAt(index);
    final previews = [...state.previewBytesList]..removeAt(index);
    state = state.copyWith(
      images: images,
      previewBytesList: previews,
      clearResult: true,
    );
  }

  void setResult(PredictionResult result) {
    state = state.copyWith(result: result);
  }

  void reset() {
    state = const ScreeningFlowState();
  }
}