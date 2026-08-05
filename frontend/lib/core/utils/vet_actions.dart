import '../platform/vet_actions_platform.dart';
import '../platform/vet_actions_stub.dart'
    if (dart.library.io) '../platform/vet_actions_mobile.dart'
    if (dart.library.html) '../platform/vet_actions_web.dart';

class VetActions {
  static final VetActionsPlatform _impl = createVetActions();

  static Future<bool> openNearbyVetSearch() => _impl.openNearbyVetSearch();

  static Future<bool> callEmergencyVet(String phoneNumber) =>
      _impl.callEmergencyVet(phoneNumber);
}