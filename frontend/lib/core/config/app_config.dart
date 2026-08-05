class AppConfig {
  static const apiBaseUrl = String.fromEnvironment(
    'API_BASE_URL',
    defaultValue: 'http://localhost:8000/api/v1',
  );
  static const emergencyVetPhone = '+1-555-0100'; // TODO: replace with a real emergency vet line for your region
}
