import 'package:flutter_test/flutter_test.dart';
import 'package:inbox_app/main.dart';

void main() {
  testWidgets('InboxApp smoke test', (WidgetTester tester) async {
    await tester.pumpWidget(const InboxExecutiveApp());
    expect(find.text('Daily Intelligence'), findsOneWidget);
  });
}
