/// Platform-agnostic contract for vet-related actions that behave
/// differently across mobile and web (specifically: calling a phone number).
abstract class VetActionsPlatform {
  /// Opens an external maps search for nearby vets. Returns true on success.
  Future<bool> openNearbyVetSearch();

  /// Mobile: attempts to open the phone dialer via a tel: link.
  /// Web: copies the number to the clipboard instead (see
  /// vet_actions_web.dart for why). Returns true if the action completed.
  Future<bool> callEmergencyVet(String phoneNumber);
}