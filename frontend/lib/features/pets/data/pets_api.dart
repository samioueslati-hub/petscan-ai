import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import '../models/pet.dart';

final petsApiProvider = Provider<PetsApi>((ref) => PetsApi(ref.watch(dioProvider)));

final petsListProvider = FutureProvider.autoDispose<List<Pet>>((ref) async {
  return ref.watch(petsApiProvider).listPets();
});

class PetsApi {
  PetsApi(this._dio);
  final Dio _dio;

  Future<List<Pet>> listPets() async {
    final response = await _dio.get('/pets');
    final data = response.data;
    if (data is! List) {
      throw const FormatException('Invalid pets response');
    }
    return data
        .whereType<Map<String, dynamic>>()
        .map(Pet.fromJson)
        .toList(growable: false);
  }

  Future<Pet> createPet({
    required String name,
    required String species,
    String? breed,
    double? ageYears,
  }) async {
    final response = await _dio.post('/pets', data: {
      'name': name,
      'species': species,
      'breed': breed,
      'age_years': ageYears,
    });
    return Pet.fromJson(response.data as Map<String, dynamic>);
  }
}