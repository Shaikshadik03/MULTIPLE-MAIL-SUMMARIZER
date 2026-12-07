import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:flutter_tts/flutter_tts.dart';
import 'package:supabase_flutter/supabase_flutter.dart';
import 'package:http/http.dart' as http;

// Supabase Configuration
const String kSupabaseUrl = 'https://oeaorhoftuivzvuupyqm.supabase.co';
const String kSupabaseAnonKey =
    'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9lYW9yaG9mdHVpdnp2dXVweXFtIiwicm9sZSI6ImFub24iLCJpYXQiOjE3ODM4Njg3NjgsImV4cCI6MjA5OTQ0NDc2OH0.BM3uNMB9um3LelTPaT_jBHsAkmsYeTezX5zoirkfTOE';

// Default Backend URL
String kBackendUrl = 'http://10.10.252.101:8000';

void main() async {
  WidgetsFlutterBinding.ensureInitialized();
  try {
    await Supabase.initialize(
      url: kSupabaseUrl,
      anonKey: kSupabaseAnonKey,
    );
  } catch (_) {}
  runApp(const InboxExecutiveApp());
}

class InboxExecutiveApp extends StatelessWidget {
  const InboxExecutiveApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'InboxAI Executive',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        brightness: Brightness.dark,
        scaffoldBackgroundColor: const Color(0xFF0E0E12),
        colorScheme: const ColorScheme.dark(
          primary: Color(0xFFD97757), // Claude Terracotta
          secondary: Color(0xFF7C5CFC), // Electric Purple
          surface: Color(0xFF181824),
        ),
        textTheme: GoogleFonts.plusJakartaSansTextTheme(
          ThemeData.dark().textTheme,
        ),
      ),
      home: const MainHomeScreen(),
    );
  }
}

class MainHomeScreen extends StatefulWidget {
  const MainHomeScreen({super.key});

  @override
  State<MainHomeScreen> createState() => _MainHomeScreenState();
}

class _MainHomeScreenState extends State<MainHomeScreen> {
  int _currentIndex = 0;

  final List<Widget> _screens = const [
    BriefingTab(),
    InboxesTab(),
    SettingsTab(),
  ];

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: _screens[_currentIndex],
      bottomNavigationBar: NavigationBar(
        selectedIndex: _currentIndex,
        onDestinationSelected: (index) => setState(() => _currentIndex = index),
        backgroundColor: const Color(0xFF13131C),
        indicatorColor: const Color(0xFFD97757).withOpacity(0.25),
        destinations: const [
          NavigationDestination(
            icon: Icon(Icons.newspaper_outlined),
            selectedIcon: Icon(Icons.newspaper_rounded, color: Color(0xFFD97757)),
            label: 'Briefing',
          ),
          NavigationDestination(
            icon: Icon(Icons.mail_outline_rounded),
            selectedIcon: Icon(Icons.mail_rounded, color: Color(0xFF7C5CFC)),
            label: 'Inboxes',
          ),
          NavigationDestination(
            icon: Icon(Icons.settings_outlined),
            selectedIcon: Icon(Icons.settings_rounded, color: Color(0xFFFFB347)),
            label: 'Settings',
          ),
        ],
      ),
    );
  }
}

// ============================================================================
// TAB 1: BRIEFING TAB (WITH AUDIO PODCAST & RADAR)
// ============================================================================
class BriefingTab extends StatefulWidget {
  const BriefingTab({super.key});

  @override
  State<BriefingTab> createState() => _BriefingTabState();
}

class _BriefingTabState extends State<BriefingTab> {
  final FlutterTts _tts = FlutterTts();
  bool _loading = true;
  bool _isPlayingAudio = false;
  double _speechRate = 0.5;
  String _selectedMode = 'morning'; // 'morning' or 'night'

  Map<String, dynamic>? _morningBriefing;
  Map<String, dynamic>? _nightBriefing;

  @override
  void initState() {
    super.initState();
    _initTts();
    _fetchBriefings();
  }

  void _initTts() async {
    await _tts.setLanguage("en-US");
    await _tts.setSpeechRate(_speechRate);
    await _tts.setPitch(1.0);

    _tts.setCompletionHandler(() {
      if (mounted) setState(() => _isPlayingAudio = false);
    });
    _tts.setErrorHandler((_) {
      if (mounted) setState(() => _isPlayingAudio = false);
    });
  }

  @override
  void dispose() {
    _tts.stop();
    super.dispose();
  }

  Future<void> _fetchBriefings() async {
    setState(() => _loading = true);

    // 1. Try fetching from Local/LAN Backend
    try {
      final resp = await http.get(Uri.parse('$kBackendUrl/api/v1/briefings/latest'))
          .timeout(const Duration(seconds: 4));
      if (resp.statusCode == 200 && resp.body.isNotEmpty && resp.body != 'null') {
        final data = json.decode(resp.body);
        setState(() {
          if (data['briefing_type'] == 'night') {
            _nightBriefing = data;
          } else {
            _morningBriefing = data;
          }
          _loading = false;
        });
        return;
      }
    } catch (_) {}

    // 2. Fallback to Supabase Cloud
    try {
      final client = Supabase.instance.client;
      for (final mode in ['morning', 'night']) {
        final res = await client
            .from('briefings')
            .select('mode, content, created_at')
            .eq('mode', mode)
            .order('created_at', ascending: false)
            .limit(1);

        if (res.isNotEmpty) {
          final row = Map<String, dynamic>.from(res.first);
          if (mode == 'morning') _morningBriefing = {'markdown_content': row['content'], 'created_at': row['created_at']};
          if (mode == 'night') _nightBriefing = {'markdown_content': row['content'], 'created_at': row['created_at']};
        }
      }
    } catch (_) {}

    if (mounted) {
      setState(() => _loading = false);
    }
  }

  void _toggleAudio() async {
    if (_isPlayingAudio) {
      await _tts.stop();
      if (mounted) setState(() => _isPlayingAudio = false);
    } else {
      final active = _selectedMode == 'morning' ? _morningBriefing : _nightBriefing;
      final text = active?['markdown_content'] as String? ?? 'No briefing text available to read.';

      final clean = text
          .replaceAll(RegExp(r'[*#_`\[\]>]'), '')
          .replaceAll(RegExp(r'https?:\/\/\S+'), '')
          .replaceAll(RegExp(r'[🌅🌙📰🏆💼🎓📚📬✨⚡🎯💡]'), '');

      if (mounted) setState(() => _isPlayingAudio = true);
      await _tts.setSpeechRate(_speechRate);
      await _tts.speak(clean);
    }
  }

  void _cycleSpeed() async {
    double next = 0.5;
    if (_speechRate == 0.5) next = 0.65;
    else if (_speechRate == 0.65) next = 0.75;
    else next = 0.5;

    setState(() => _speechRate = next);
    await _tts.setSpeechRate(next);
  }

  @override
  Widget build(BuildContext context) {
    final activeData = _selectedMode == 'morning' ? _morningBriefing : _nightBriefing;
    final content = activeData?['markdown_content'] as String? ??
        '🌅 No daily briefing generated yet.\n\nConnect your inboxes in the "Inboxes" tab or tap "Run Scan" to generate your first zero-noise briefing!';

    return Scaffold(
      appBar: AppBar(
        backgroundColor: const Color(0xFF0E0E12),
        elevation: 0,
        title: Text(
          'Daily Intelligence',
          style: GoogleFonts.playfairDisplay(
            fontWeight: FontWeight.w700,
            fontSize: 21,
            color: Colors.white,
          ),
        ),
        actions: [
          IconButton(
            icon: const Icon(Icons.refresh_rounded, color: Color(0xFFD97757)),
            onPressed: _fetchBriefings,
            tooltip: 'Refresh',
          ),
        ],
      ),
      body: _loading
          ? const Center(child: CircularProgressIndicator(color: Color(0xFFD97757)))
          : RefreshIndicator(
              color: const Color(0xFFD97757),
              onRefresh: _fetchBriefings,
              child: ListView(
                padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 12),
                children: [
                  // Mode Selector Pill (Morning / Night)
                  Container(
                    decoration: BoxDecoration(
                      color: const Color(0xFF181824),
                      borderRadius: BorderRadius.circular(12),
                      border: Border.all(color: const Color(0xFF262638)),
                    ),
                    padding: const EdgeInsets.all(4),
                    child: Row(
                      children: [
                        Expanded(
                          child: GestureDetector(
                            onTap: () => setState(() => _selectedMode = 'morning'),
                            child: Container(
                              padding: const EdgeInsets.symmetric(vertical: 10),
                              decoration: BoxDecoration(
                                color: _selectedMode == 'morning'
                                    ? const Color(0xFFD97757).withOpacity(0.2)
                                    : Colors.transparent,
                                borderRadius: BorderRadius.circular(8),
                                border: _selectedMode == 'morning'
                                    ? Border.all(color: const Color(0xFFD97757))
                                    : null,
                              ),
                              alignment: Alignment.center,
                              child: Text(
                                '🌅 Morning (8 AM)',
                                style: TextStyle(
                                  fontWeight: FontWeight.w600,
                                  color: _selectedMode == 'morning' ? Colors.white : Colors.grey,
                                ),
                              ),
                            ),
                          ),
                        ),
                        Expanded(
                          child: GestureDetector(
                            onTap: () => setState(() => _selectedMode = 'night'),
                            child: Container(
                              padding: const EdgeInsets.symmetric(vertical: 10),
                              decoration: BoxDecoration(
                                color: _selectedMode == 'night'
                                    ? const Color(0xFF7C5CFC).withOpacity(0.2)
                                    : Colors.transparent,
                                borderRadius: BorderRadius.circular(8),
                                border: _selectedMode == 'night'
                                    ? Border.all(color: const Color(0xFF7C5CFC))
                                    : null,
                              ),
                              alignment: Alignment.center,
                              child: Text(
                                '🌙 Night (8 PM)',
                                style: TextStyle(
                                  fontWeight: FontWeight.w600,
                                  color: _selectedMode == 'night' ? Colors.white : Colors.grey,
                                ),
                              ),
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),

                  const SizedBox(height: 16),

                  // Audio Podcast Player Card
                  Container(
                    padding: const EdgeInsets.all(16),
                    decoration: BoxDecoration(
                      color: const Color(0xFF181824),
                      borderRadius: BorderRadius.circular(16),
                      border: Border.all(
                        color: _isPlayingAudio ? const Color(0xFFD97757) : const Color(0xFF262638),
                        width: _isPlayingAudio ? 1.5 : 1,
                      ),
                    ),
                    child: Row(
                      children: [
                        Container(
                          width: 46,
                          height: 46,
                          decoration: const BoxDecoration(
                            shape: BoxShape.circle,
                            color: Color(0xFFD97757),
                          ),
                          child: IconButton(
                            icon: Icon(
                              _isPlayingAudio ? Icons.pause_rounded : Icons.play_arrow_rounded,
                              color: Colors.white,
                              size: 26,
                            ),
                            onPressed: _toggleAudio,
                          ),
                        ),
                        const SizedBox(width: 14),
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(
                                _isPlayingAudio ? '🎙️ Reading Aloud...' : 'Listen to Audio Briefing',
                                style: const TextStyle(
                                  fontWeight: FontWeight.w700,
                                  fontSize: 14.5,
                                  color: Colors.white,
                                ),
                              ),
                              const SizedBox(height: 2),
                              Text(
                                _isPlayingAudio ? 'AIRA voice narrator is active' : 'Tap to listen on the go',
                                style: const TextStyle(fontSize: 12, color: Colors.grey),
                              ),
                            ],
                          ),
                        ),
                        InkWell(
                          onTap: _cycleSpeed,
                          borderRadius: BorderRadius.circular(8),
                          child: Container(
                            padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                            decoration: BoxDecoration(
                              color: const Color(0xFF0E0E12),
                              borderRadius: BorderRadius.circular(8),
                              border: Border.all(color: const Color(0xFF262638)),
                            ),
                            child: Text(
                              _speechRate == 0.5 ? '1.0x' : (_speechRate == 0.65 ? '1.25x' : '1.5x'),
                              style: const TextStyle(
                                fontSize: 12,
                                fontWeight: FontWeight.w700,
                                color: Color(0xFFD97757),
                              ),
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),

                  const SizedBox(height: 18),

                  // Briefing Content Card
                  Container(
                    width: double.infinity,
                    padding: const EdgeInsets.all(18),
                    decoration: BoxDecoration(
                      color: const Color(0xFF13131C),
                      borderRadius: BorderRadius.circular(16),
                      border: Border.all(color: const Color(0xFF262638)),
                    ),
                    child: SelectableText(
                      content,
                      style: GoogleFonts.jetBrainsMono(
                        fontSize: 13.5,
                        height: 1.6,
                        color: const Color(0xFFE4E4E7),
                      ),
                    ),
                  ),

                  const SizedBox(height: 36),
                ],
              ),
            ),
    );
  }
}

// ============================================================================
// TAB 2: CONNECTED INBOXES TAB
// ============================================================================
class InboxesTab extends StatefulWidget {
  const InboxesTab({super.key});

  @override
  State<InboxesTab> createState() => _InboxesTabState();
}

class _InboxesTabState extends State<InboxesTab> {
  List<dynamic> _inboxes = [];
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _fetchInboxes();
  }

  Future<void> _fetchInboxes() async {
    setState(() => _loading = true);
    try {
      final res = await http.get(Uri.parse('$kBackendUrl/api/v1/inboxes'))
          .timeout(const Duration(seconds: 4));
      if (res.statusCode == 200) {
        setState(() {
          _inboxes = json.decode(res.body);
          _loading = false;
        });
        return;
      }
    } catch (_) {}

    setState(() => _loading = false);
  }

  void _showAddModal() {
    final emailCtrl = TextEditingController();
    final pwdCtrl = TextEditingController();
    String label = 'College';
    bool submitting = false;
    String? statusMsg;

    showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      backgroundColor: const Color(0xFF181824),
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
      ),
      builder: (ctx) {
        return StatefulBuilder(
          builder: (ctx, setModalState) {
            return Padding(
              padding: EdgeInsets.only(
                left: 20,
                right: 20,
                top: 24,
                bottom: MediaQuery.of(ctx).viewInsets.bottom + 24,
              ),
              child: Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'Connect New Inbox',
                    style: GoogleFonts.playfairDisplay(
                      fontSize: 19,
                      fontWeight: FontWeight.w700,
                      color: Colors.white,
                    ),
                  ),
                  const SizedBox(height: 6),
                  const Text(
                    'Requires a 16-character Google App Password with 2FA ON.',
                    style: TextStyle(fontSize: 12.5, color: Colors.grey),
                  ),
                  const SizedBox(height: 16),
                  DropdownButtonFormField<String>(
                    value: label,
                    dropdownColor: const Color(0xFF181824),
                    decoration: const InputDecoration(labelText: 'Account Category'),
                    items: const [
                      DropdownMenuItem(value: 'College', child: Text('🎓 College Email')),
                      DropdownMenuItem(value: 'Projects', child: Text('💻 Projects / Dev')),
                      DropdownMenuItem(value: 'Personal', child: Text('🏠 Personal Email')),
                      DropdownMenuItem(value: 'Career', child: Text('💼 Career / Jobs')),
                    ],
                    onChanged: (val) => setModalState(() => label = val ?? 'College'),
                  ),
                  const SizedBox(height: 12),
                  TextField(
                    controller: emailCtrl,
                    decoration: const InputDecoration(labelText: 'Gmail Address', hintText: 'user@gmail.com'),
                  ),
                  const SizedBox(height: 12),
                  TextField(
                    controller: pwdCtrl,
                    obscureText: true,
                    decoration: const InputDecoration(labelText: '16-Letter App Password', hintText: 'abcd efgh ijkl mnop'),
                  ),
                  if (statusMsg != null) ...[
                    const SizedBox(height: 12),
                    Text(statusMsg!, style: const TextStyle(fontSize: 12, color: Color(0xFFFFB347))),
                  ],
                  const SizedBox(height: 20),
                  SizedBox(
                    width: double.infinity,
                    height: 48,
                    child: ElevatedButton(
                      style: ElevatedButton.styleFrom(
                        backgroundColor: const Color(0xFFD97757),
                        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                      ),
                      onPressed: submitting
                          ? null
                          : () async {
                              setModalState(() {
                                submitting = true;
                                statusMsg = 'Testing IMAP connection with Gmail...';
                              });
                              try {
                                final res = await http.post(
                                  Uri.parse('$kBackendUrl/api/v1/inboxes'),
                                  headers: {'Content-Type': 'application/json'},
                                  body: json.encode({
                                    'account_label': label,
                                    'email_address': emailCtrl.text.trim(),
                                    'app_password': pwdCtrl.text.trim(),
                                  }),
                                );
                                if (res.statusCode == 201) {
                                  Navigator.pop(ctx);
                                  _fetchInboxes();
                                } else {
                                  setModalState(() {
                                    submitting = false;
                                    statusMsg = 'Failed: ${res.body}';
                                  });
                                }
                              } catch (e) {
                                setModalState(() {
                                  submitting = false;
                                  statusMsg = 'Network error connecting to backend.';
                                });
                              }
                            },
                      child: submitting
                          ? const SizedBox(width: 20, height: 20, child: CircularProgressIndicator(color: Colors.white, strokeWidth: 2))
                          : const Text('Test & Connect Inbox', style: TextStyle(fontWeight: FontWeight.w700)),
                    ),
                  ),
                ],
              ),
            );
          },
        );
      },
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        backgroundColor: const Color(0xFF0E0E12),
        elevation: 0,
        title: Text(
          'Connected Inboxes',
          style: GoogleFonts.playfairDisplay(
            fontWeight: FontWeight.w700,
            fontSize: 21,
            color: Colors.white,
          ),
        ),
        actions: [
          IconButton(
            icon: const Icon(Icons.add_rounded, color: Color(0xFFD97757)),
            onPressed: _showAddModal,
            tooltip: 'Add Inbox',
          ),
        ],
      ),
      body: _loading
          ? const Center(child: CircularProgressIndicator(color: Color(0xFFD97757)))
          : _inboxes.isEmpty
              ? Center(
                  child: Column(
                    mainAxisAlignment: MainAxisAlignment.center,
                    children: [
                      const Icon(Icons.mail_outline, size: 56, color: Colors.grey),
                      const SizedBox(height: 12),
                      const Text('No inboxes connected yet', style: TextStyle(fontSize: 16, color: Colors.white)),
                      const SizedBox(height: 6),
                      const Text('Connect your 4–6 accounts for automated triage', style: TextStyle(fontSize: 12, color: Colors.grey)),
                      const SizedBox(height: 20),
                      ElevatedButton.icon(
                        style: ElevatedButton.styleFrom(backgroundColor: const Color(0xFFD97757)),
                        onPressed: _showAddModal,
                        icon: const Icon(Icons.add),
                        label: const Text('Connect First Inbox'),
                      ),
                    ],
                  ),
                )
              : ListView.builder(
                  padding: const EdgeInsets.all(16),
                  itemCount: _inboxes.length,
                  itemBuilder: (ctx, i) {
                    final item = _inboxes[i];
                    return Container(
                      margin: const EdgeInsets.only(bottom: 12),
                      padding: const EdgeInsets.all(16),
                      decoration: BoxDecoration(
                        color: const Color(0xFF181824),
                        borderRadius: BorderRadius.circular(14),
                        border: Border.all(color: const Color(0xFF262638)),
                      ),
                      child: Row(
                        children: [
                          Container(
                            padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                            decoration: BoxDecoration(
                              color: const Color(0xFF7C5CFC).withOpacity(0.2),
                              borderRadius: BorderRadius.circular(6),
                              border: Border.all(color: const Color(0xFF7C5CFC)),
                            ),
                            child: Text(
                              item['account_label'] ?? 'Inbox',
                              style: const TextStyle(fontSize: 11, fontWeight: FontWeight.bold, color: Color(0xFF7C5CFC)),
                            ),
                          ),
                          const SizedBox(width: 12),
                          Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(
                                  item['email_address'] ?? '',
                                  style: const TextStyle(fontWeight: FontWeight.w600, color: Colors.white, fontSize: 14),
                                ),
                                const SizedBox(height: 2),
                                Text(
                                  item['last_status'] ?? 'Active',
                                  style: const TextStyle(color: Colors.grey, fontSize: 11.5),
                                ),
                              ],
                            ),
                          ),
                          const Icon(Icons.check_circle_rounded, color: Color(0xFF10B981), size: 20),
                        ],
                      ),
                    );
                  },
                ),
    );
  }
}

// ============================================================================
// TAB 3: SETTINGS TAB
// ============================================================================
class SettingsTab extends StatefulWidget {
  const SettingsTab({super.key});

  @override
  State<SettingsTab> createState() => _SettingsTabState();
}

class _SettingsTabState extends State<SettingsTab> {
  final urlCtrl = TextEditingController(text: kBackendUrl);

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        backgroundColor: const Color(0xFF0E0E12),
        elevation: 0,
        title: Text(
          'Settings & Sync',
          style: GoogleFonts.playfairDisplay(
            fontWeight: FontWeight.w700,
            fontSize: 21,
            color: Colors.white,
          ),
        ),
      ),
      body: ListView(
        padding: const EdgeInsets.all(20),
        children: [
          const Text('Backend Host URL (Wi-Fi IP)', style: TextStyle(fontWeight: FontWeight.w600, color: Colors.white)),
          const SizedBox(height: 4),
          const Text('The laptop IP address running InboxAI server:', style: TextStyle(fontSize: 12, color: Colors.grey)),
          const SizedBox(height: 10),
          TextField(
            controller: urlCtrl,
            decoration: const InputDecoration(
              border: OutlineInputBorder(),
              hintText: 'http://10.10.252.101:8000',
            ),
          ),
          const SizedBox(height: 14),
          ElevatedButton(
            style: ElevatedButton.styleFrom(backgroundColor: const Color(0xFFD97757)),
            onPressed: () {
              setState(() => kBackendUrl = urlCtrl.text.trim());
              ScaffoldMessenger.of(context).showSnackBar(
                const SnackBar(content: Text('Host URL updated!')),
              );
            },
            child: const Text('Save Host URL'),
          ),
          const SizedBox(height: 30),
          const Divider(color: Color(0xFF262638)),
          const SizedBox(height: 16),
          const Text('App Information', style: TextStyle(fontWeight: FontWeight.bold, color: Colors.white)),
          const SizedBox(height: 8),
          const Text('App: InboxAI Executive Assistant', style: TextStyle(color: Colors.grey, fontSize: 13)),
          const Text('Version: 1.0.0 (Standalone Mobile Build)', style: TextStyle(color: Colors.grey, fontSize: 13)),
          const Text('Package ID: com.inboxai.inbox_app', style: TextStyle(color: Colors.grey, fontSize: 13)),
        ],
      ),
    );
  }
}
