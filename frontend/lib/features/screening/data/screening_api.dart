import 'dart:convert';

import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:image_picker/image_picker.dart';

import '../../../core/network/api_client.dart';
import '../models/prediction_result.dart';

final screeningApiProvider =
    Provider<ScreeningApi>((ref) => ScreeningApi(ref.watch(dioProvider)));

class ScreeningApi {
  ScreeningApi(this._dio);
  final Dio _dio;

  Future<PredictionResult> screen({
    required List<XFile> images,
    required String species,
    required String bodyArea,
    required List<Map<String, String>> symptoms,
    String? petId,
  }) async {
    final form = FormData.fromMap({
      'species': species,
      'body_area': bodyArea,
      'symptoms_json': jsonEncode(symptoms),
      'pet_id': petId ?? '',
    });

    for (final image in images) {
      final bytes = await image.readAsBytes();
      form.files.add(MapEntry(
        'images',
        MultipartFile.fromBytes(
          bytes,
          filename: image.name.isEmpty ? 'upload.jpg' : image.name,
        ),
      ));
    }

    final response = await _dio.post('/predictions/screen', data: form);
    return PredictionResult.fromJson(response.data as Map<String, dynamic>);
  }
}