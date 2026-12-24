// Tests the rules of the settings menu with the real settings.json. Run: python tools/settings/check_settings.py
#include "Settings/SettingsCore.h"

#include <cstdio>
#include <fstream>
#include <iterator>
#include <random>
#include <set>

static int Failed = 0;
static void Check(bool bOk, const std::string& What) { if (!bOk) { ++Failed; std::printf("FAIL %s\n", What.c_str()); } }

static bool KeysAreClean(const pestset::Settings& S)
{
	for (const bool bArena : { false, true })
	{
		std::set<std::string> Seen, Reached;
		for (const pestset::Action& A : S.actions)
		{
			if (!A.In(bArena)) { continue; }
			if (!Seen.insert(A.key).second) { return false; }
			if (S.ToGame(A.key, bArena) != A.normal || S.ToPlayer(A.normal, bArena) != A.key) { return false; }
			Reached.insert(S.ToGame(A.key, bArena));
		}
		if (Reached.size() != Seen.size()) { return false; }
	}
	return true;
}

int main(int, char** Args)
{
	std::ifstream File(Args[1], std::ios::binary);
	const std::string Json((std::istreambuf_iterator<char>(File)), std::istreambuf_iterator<char>());
	pestset::Settings S;
	std::string Error;
	if (!S.Load(Json, Error)) { std::printf("FAIL %s\n", Error.c_str()); return 1; }
	Check(KeysAreClean(S), "normal keys are unique in each place");
	Check(S.Current() == S.defaultPreset, "a new player starts on the default preset");
	Check(S.Save().empty(), "nothing to save at the start");

	for (const pestset::Preset& P : S.presets) { Check(S.Use(P.id) && S.Current() == P.id, "preset " + P.id); }
	S.Use("Light");
	Check(S.Set("Shadows", "High") && S.Current().empty(), "a change by hand leaves the preset");
	Check(!S.Set("Shadows", "Nonsense") && S.Find("Shadows")->value == "High", "unknown choice refused");
	Check(S.Set("ResolutionScale", "68.2") && S.Find("ResolutionScale")->value == "70", "slider rounds to its step");
	Check(S.Set("ResolutionScale", "500") && S.Find("ResolutionScale")->value == "100", "slider is clamped");
	Check(!S.Set("ResolutionScale", "abc") && !S.Set("ResolutionScale", "nan"), "slider refuses words");
	Check(S.Set("FieldOfView", "5") && S.Find("FieldOfView")->Shown() == "+5\xC2\xB0", "field of view shows a plus");
	Check(S.Set("FieldOfView", "0") && S.Find("FieldOfView")->Shown() == "Normal", "field of view shows Normal");
	Check(S.Step("ShowFps", 1) && !S.Step("ShowFps", 1) && S.IsOn("ShowFps"), "a switch stops at its end");

	// Medium gives back what Off changed.
	S.Set("Shadows", "Medium");
	bool bGivesBack = false;
	for (const pestset::Var& V : S.Vars(*S.Find("Shadows"))) { bGivesBack |= V.name == "r.ShadowQuality" && V.bReset; }
	Check(bGivesBack, "medium shadows reset r.ShadowQuality");

	// Saving and loading
	S.SetKey("Use", "F");
	const std::vector<std::string> Saved = S.Save();
	pestset::Settings Other;
	Other.Load(Json, Error);
	Other.Restore(Saved);
	Check(Other.Save() == Saved && Other.FindAction("Third")->key == "e", "saved settings come back");
	Other.Restore({ "Gone=1", "Shadows=Purple", "rubbish", "Key.Use=R", "Key.Gone=X", "Volume=" });
	Check(Other.Save().empty(), "a broken file falls back to normal");

	// Keys
	S.Reset("Controls");
	Check(S.SetKey("Use", "F") == pestset::Bind::Ok && S.ToGame("F", false) == "e" && S.ToGame("E", false) == "f" && S.ToGame("E", true).empty(), "swapping E and F");
	Check(S.SetKey("Use", "Escape") == pestset::Bind::Fixed && S.SetKey("Wave", "Three") == pestset::Bind::Fixed, "fixed keys refused");
	S.Reset("Controls");
	Check(S.SetKey("Fire", "E") == pestset::Bind::Needed && S.FindAction("Fire")->key == "leftmousebutton", "a swap that can't work changes nothing");
	Check(S.SetKey("NextSlot", "E") == pestset::Bind::Ok && S.FindAction("Use")->key == "r" && S.FindAction("Reload")->key == "e", "three way swap");
	Check(KeysAreClean(S), "three way swap leaves every key unique");
	std::mt19937 Dice(7);
	std::vector<std::string> Pool = { "P", "O", "ThumbMouseButton", "MiddleMouseButton", "One", "Four", "LeftMouseButton", "Escape", "CapsLock" };
	for (const pestset::Action& A : S.actions) { Pool.push_back(A.normal); }
	for (int I = 0; I < 20000; ++I)
	{
		S.SetKey(S.actions[Dice() % S.actions.size()].id, Pool[Dice() % Pool.size()]);
		if (!KeysAreClean(S)) { Check(false, "random swaps keep every key unique"); break; }
	}
	const std::vector<std::string> Wild = S.Save();
	Other.Restore(Wild);
	Check(Other.Save() == Wild, "random keys survive saving");

	// Graphics chips
	for (const char* Name : { "Intel(R) UHD Graphics 620", "Intel(R) Iris(R) Xe Graphics", "Intel(R) Arc(TM) Graphics", "Intel(R) Arc(TM) 140V GPU (16GB)", "AMD Radeon(TM) Graphics", "AMD Radeon(TM) Vega 8 Graphics", "AMD Radeon 780M Graphics", "AMD Radeon(TM) 890M" })
		Check(pestset::IsIntegrated(Name), std::string("integrated: ") + Name);
	for (const char* Name : { "NVIDIA GeForce GTX 1660 Ti", "NVIDIA GeForce RTX 4070 Laptop GPU", "AMD Radeon RX 6600", "AMD Radeon RX 7600M XT", "Intel(R) Arc(TM) A770 Graphics", "Intel(R) Arc(TM) B580 Graphics", "Microsoft Basic Render Driver", "" })
		Check(!pestset::IsIntegrated(Name), std::string("own card: ") + Name);

	std::printf(Failed ? "%d checks failed\n" : "settings rules: all checks passed\n", Failed);
	return Failed != 0;
}
