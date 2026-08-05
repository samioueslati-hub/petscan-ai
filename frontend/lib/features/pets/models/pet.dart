class Pet {
  const Pet({
    required this.id,
    required this.name,
    required this.species,
    this.breed,
    this.ageYears,
  });

  final String id;
  final String name;
  final String species;
  final String? breed;
  final double? ageYears;

  factory Pet.fromJson(Map<String, dynamic> json) {
    return Pet(
      id: json['id'] as String,
      name: json['name'] as String,
      species: json['species'] as String,
      breed: json['breed'] as String?,
      ageYears: (json['age_years'] as num?)?.toDouble(),
    );
  }
}