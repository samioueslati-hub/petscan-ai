import 'package:flutter_test/flutter_test.dart';
import 'package:petscan_ai/app/app.dart';

void main() {
  testWidgets('shows PetScan login screen', (WidgetTester tester) async {
    await tester.pumpWidget(const PetScanApp());

    expect(find.text('PetScan AI'), findsOneWidget);
    expect(find.text('AI-powered pet health screening assistant'), findsOneWidget);
    expect(find.text('Sign in'), findsOneWidget);
  });
}
