#include "Settings/SettingsCore.h"

#include "Restaurant/PrJson.h"

#include <algorithm>
#include <cctype>
#include <cmath>
#include <cstdlib>

namespace pestset
{
	using pr::Json;

	/** Numbers as short as possible: 1, 0.4. */
	static std::string Short(double Value)
	{
		char Text[32];
		std::snprintf(Text, sizeof(Text), "%g", Value);
		return Text;
	}
	static std::string Plain(const Json& In) { return In.type == Json::Type::Number ? Short(In.number) : In.text; }
	static bool Has(const std::vector<std::string>& List, const std::string& What) { return std::find(List.begin(), List.end(), What) != List.end(); }
	/** Unreal doesn't keep the case of names in a packaged game, so all key names are compared in small letters. */
	static std::string Low(std::string In)
	{
		for (char& C : In) { C = static_cast<char>(std::tolower(static_cast<unsigned char>(C))); }
		return In;
	}
	static bool Overlap(Where A, Where B) { return A == B || A == Where::Both || B == Where::Both; }

	int Row::Index() const
	{
		for (size_t I = 0; I < choices.size(); ++I) { if (choices[I].id == value) { return static_cast<int>(I); } }
		return -1;
	}

	float Row::Number() const { return static_cast<float>(std::strtod(value.c_str(), nullptr)); }

	std::string Row::Shown() const
	{
		if (kind == Kind::Choice) { const int I = Index(); return I < 0 ? value : choices[static_cast<size_t>(I)].name; }
		if (kind == Kind::Resolution) { return value; }
		if (bSigned && Number() == 0.f) { return "Normal"; }
		return (bSigned && Number() > 0.f ? "+" : "") + value + unit;
	}

	bool Settings::Load(const std::string& Source, std::string& Error)
	{
		Json Root;
		if (!Json::Parse(Source, Root, Error)) { return false; }
		*this = Settings();
		defaultPreset = Root["defaultPreset"].text;
		integratedPreset = Root["integratedPreset"].text;
		arenaPawn = Root["arenaPawn"].text;
		for (const Json& T : Root["tabs"].items)
		{
			Tab Page;
			Page.id = T["id"].text;
			Page.name = T["name"].text;
			for (const Json& R : T["rows"].items)
			{
				Row Out;
				Out.id = R["id"].text;
				Out.name = R["name"].text;
				Out.hint = R["hint"].text;
				Out.unit = R["unit"].text;
				Out.use = R["use"].text;
				Out.cvar = R["cvar"].text;
				Out.asset = R["asset"].text;
				Out.bSigned = R["signed"].B();
				Out.bPreset = R["preset"].B();
				Out.min = R["min"].F();
				Out.max = R["max"].F(1.f);
				Out.step = R["step"].F(1.f);
				const std::string& Type = R["type"].text;
				Out.kind = Type == "slider" ? Kind::Slider : Type == "resolution" ? Kind::Resolution : Kind::Choice;
				for (const Json& C : R["choices"].items)
				{
					Choice Option;
					Option.id = C["id"].text;
					Option.name = C["name"].text;
					const Json& Vars = C["set"];
					for (size_t I = 0; I < Vars.keys.size(); ++I) { Option.set.push_back({ Vars.keys[I], Plain(Vars.items[I]), Vars.items[I].IsNull() }); }
					Out.choices.push_back(std::move(Option));
				}
				Out.normal = Out.value = Plain(R["default"]);
				if (Out.id.empty() || (Out.kind == Kind::Choice && Out.Index() < 0) || (Out.kind == Kind::Slider && !(Out.step > 0.f)))
				{
					Error = "Bad settings row " + Out.id;
					return false;
				}
				Page.rows.push_back(std::move(Out));
			}
			tabs.push_back(std::move(Page));
		}
		for (const Json& P : Root["presets"].items)
		{
			Preset Out;
			Out.id = P["id"].text;
			Out.name = P["name"].text;
			Out.hint = P["hint"].text;
			const Json& Values = P["values"];
			for (size_t I = 0; I < Values.keys.size(); ++I) { Out.values.emplace_back(Values.keys[I], Plain(Values.items[I])); }
			presets.push_back(std::move(Out));
		}
		for (const Json& G : Root["keys"].items)
		{
			for (const Json& K : G["keys"].items)
			{
				Action Out;
				Out.id = K["id"].text;
				Out.name = K["name"].text;
				Out.normal = Out.key = Low(K["key"].text);
				Out.where = K["where"].text == "day" ? Where::Day : K["where"].text == "arena" ? Where::Arena : Where::Both;
				Out.group = static_cast<int>(groups.size());
				actions.push_back(std::move(Out));
			}
			groups.push_back(G["name"].text);
		}
		const auto Names = [](const Json& List) { std::vector<std::string> Out; for (const Json& Entry : List.items) { Out.push_back(Low(Entry.text)); } return Out; };
		fixedBoth = Names(Root["fixedKeys"]["both"]);
		fixedDay = Names(Root["fixedKeys"]["day"]);
		fixedArena = Names(Root["fixedKeys"]["arena"]);
		if (tabs.empty()) { Error = "No tabs"; return false; }
		return true;
	}

	// ------------------------------------------------------------ values

	const Row* Settings::Find(const std::string& Id) const
	{
		for (const Tab& Page : tabs) { for (const Row& Entry : Page.rows) { if (Entry.id == Id) { return &Entry; } } }
		return nullptr;
	}

	Row* Settings::Edit(const std::string& Id) { return const_cast<Row*>(Find(Id)); }

	bool Settings::Set(const std::string& Id, const std::string& Value)
	{
		Row* Entry = Edit(Id);
		if (!Entry) { return false; }
		if (Entry->kind == Kind::Choice)
		{
			if (std::none_of(Entry->choices.begin(), Entry->choices.end(), [&Value](const Choice& C) { return C.id == Value; })) { return false; }
			Entry->value = Value;
		}
		else if (Entry->kind == Kind::Slider)
		{
			char* Stop = nullptr;
			const double Wanted = std::strtod(Value.c_str(), &Stop);
			if (Stop == Value.c_str() || !std::isfinite(Wanted)) { return false; }
			const double Steps = std::round((std::clamp(Wanted, static_cast<double>(Entry->min), static_cast<double>(Entry->max)) - Entry->min) / Entry->step);
			Entry->value = Short(std::min(static_cast<double>(Entry->max), Entry->min + Steps * Entry->step));
		}
		else { Entry->value = Value; }
		return true;
	}

	bool Settings::Step(const std::string& Id, int By)
	{
		const Row* Entry = Find(Id);
		if (!Entry || Entry->kind == Kind::Resolution) { return false; }
		const std::string Before = Entry->value;
		if (Entry->kind == Kind::Slider) { Set(Id, Short(static_cast<double>(Entry->Number()) + By * static_cast<double>(Entry->step))); }
		else { Set(Id, Entry->choices[static_cast<size_t>(std::clamp(Entry->Index() + By, 0, static_cast<int>(Entry->choices.size()) - 1))].id); }
		return Entry->value != Before;
	}

	bool Settings::IsOn(const std::string& Id) const { const Row* Entry = Find(Id); return Entry && Entry->value == "On"; }
	float Settings::Number(const std::string& Id) const { const Row* Entry = Find(Id); return Entry ? Entry->Number() : 0.f; }

	bool Settings::Use(const std::string& PresetId)
	{
		for (const Preset& P : presets)
		{
			if (P.id != PresetId) { continue; }
			for (const auto& Value : P.values) { Set(Value.first, Value.second); }
			return true;
		}
		return false;
	}

	std::string Settings::Current() const
	{
		for (const Preset& P : presets)
		{
			if (std::all_of(P.values.begin(), P.values.end(), [this](const auto& Value) { const Row* Entry = Find(Value.first); return Entry && Entry->value == Value.second; })) { return P.id; }
		}
		return std::string();
	}

	void Settings::Reset(const std::string& TabId)
	{
		for (Tab& Page : tabs) { if (Page.id == TabId) { for (Row& Entry : Page.rows) { Entry.value = Entry.normal; } } }
		if (TabId == "Controls") { for (Action& Entry : actions) { Entry.key = Entry.normal; } }
	}

	std::vector<Var> Settings::Vars(const Row& In) const
	{
		if (!In.cvar.empty()) { return { Var{ In.cvar, In.value, false } }; }
		const int I = In.kind == Kind::Choice ? In.Index() : -1;
		return I < 0 ? std::vector<Var>() : In.choices[static_cast<size_t>(I)].set;
	}

	std::vector<std::string> Settings::Save() const
	{
		std::vector<std::string> Out;
		for (const Tab& Page : tabs) { for (const Row& Entry : Page.rows) { if (Entry.value != Entry.normal) { Out.push_back(Entry.id + "=" + Entry.value); } } }
		for (const Action& Entry : actions) { if (Entry.key != Entry.normal) { Out.push_back("Key." + Entry.id + "=" + Entry.key); } }
		return Out;
	}

	void Settings::Restore(const std::vector<std::string>& Lines)
	{
		for (Tab& Page : tabs) { for (Row& Entry : Page.rows) { Entry.value = Entry.normal; } }
		for (Action& Entry : actions) { Entry.key = Entry.normal; }
		for (const std::string& Line : Lines)
		{
			const size_t At = Line.find('=');
			if (At == std::string::npos) { continue; }
			const std::string Name = Line.substr(0, At), Value = Line.substr(At + 1);
			if (Name.compare(0, 4, "Key.") != 0) { Set(Name, Value); continue; }
			for (Action& Entry : actions) { if (Entry.id == Name.substr(4) && !Value.empty()) { Entry.key = Low(Value); } }
		}
		// A file from an older version, or one edited by hand, may give two actions one key.
		for (const Action& Entry : actions)
		{
			if (UserOf(Entry.key, Entry) || IsFixed(Entry.key, Entry.where)) { for (Action& Each : actions) { Each.key = Each.normal; } break; }
		}
	}

	// ------------------------------------------------------------ keys

	bool Settings::IsFixed(const std::string& Key, Where Place) const
	{
		return Has(fixedBoth, Key) || (Place != Where::Arena && Has(fixedDay, Key)) || (Place != Where::Day && Has(fixedArena, Key));
	}

	const Action* Settings::FindAction(const std::string& Id) const
	{
		for (const Action& Entry : actions) { if (Entry.id == Id) { return &Entry; } }
		return nullptr;
	}

	const Action* Settings::UserOf(const std::string& Key, const Action& For) const
	{
		for (const Action& Entry : actions) { if (&Entry != &For && Entry.key == Key && Overlap(Entry.where, For.where)) { return &Entry; } }
		return nullptr;
	}

	Bind Settings::SetKey(const std::string& ActionId, const std::string& KeyName)
	{
		const std::string Key = Low(KeyName);
		Action* Mine = const_cast<Action*>(FindAction(ActionId));
		if (!Mine || Key.empty() || IsFixed(Key, Mine->where)) { return Bind::Fixed; }
		if (Mine->key == Key) { return Bind::Ok; }
		const std::string Old = Mine->key;
		std::vector<Action*> Users, Third;
		for (Action& Entry : actions) { if (&Entry != Mine && Entry.key == Key && Overlap(Entry.where, Mine->where)) { Users.push_back(&Entry); } }
		// Someone used everywhere may bring the old key to a place where another action has it. That one takes the new key's old place.
		for (const Action* User : Users)
		{
			if (IsFixed(Old, User->where)) { return Bind::Needed; }
			for (Action& Entry : actions)
			{
				if (&Entry == Mine || &Entry == User || Entry.key != Old || !Overlap(Entry.where, User->where)) { continue; }
				if (IsFixed(Key, Entry.where)) { return Bind::Needed; }
				Third.push_back(&Entry);
			}
		}
		for (Action* User : Users) { User->key = Old; }
		for (Action* Entry : Third) { Entry->key = Key; }
		Mine->key = Key;
		return Bind::Ok;
	}

	std::string Settings::ToGame(const std::string& KeyName, bool bArena) const
	{
		const std::string Pressed = Low(KeyName);
		bool bMoved = false;
		for (const Action& Entry : actions)
		{
			if (!Entry.In(bArena)) { continue; }
			if (Entry.key == Pressed) { return Entry.normal; }
			bMoved |= Entry.normal == Pressed;
		}
		return bMoved ? std::string() : Pressed;
	}

	std::string Settings::ToPlayer(const std::string& KeyName, bool bArena) const
	{
		const std::string GameKey = Low(KeyName);
		for (const Action& Entry : actions) { if (Entry.In(bArena) && Entry.normal == GameKey) { return Entry.key; } }
		return GameKey;
	}

	// ------------------------------------------------------------ graphics chips

	bool IsIntegrated(const std::string& Adapter)
	{
		std::string Name = Low(Adapter);
		for (const char* Mark : { "(r)", "(tm)" }) { for (size_t At; (At = Name.find(Mark)) != std::string::npos;) { Name.erase(At, std::string(Mark).size()); } }
		const auto Seen = [&Name](const char* What) { return Name.find(What) != std::string::npos; };
		if (Seen("intel"))
		{
			// Arc A380 or B580 is a card. "Arc Graphics" and "Arc 140V" are inside the processor.
			const size_t Arc = Name.find("arc ");
			if (Arc == std::string::npos) { return true; }
			const std::string Model = Name.substr(Arc + 4);
			const bool bCard = Model.size() > 1 && (Model[0] == 'a' || Model[0] == 'b') && std::isdigit(static_cast<unsigned char>(Model[1]));
			return !bCard;
		}
		if (Seen("radeon"))
		{
			if (Seen(" rx ") || Seen(" pro ")) { return false; }
			if (Seen("radeon graphics") || Seen("vega")) { return true; }
			// Radeon 680M, 780M, 890M
			for (size_t I = 3; I < Name.size(); ++I)
			{
				const auto Digit = [&Name](size_t At) { return std::isdigit(static_cast<unsigned char>(Name[At])) != 0; };
				if (Name[I] == 'm' && Digit(I - 1) && Digit(I - 2) && Digit(I - 3) && (I < 4 || !Digit(I - 4)) && (I + 1 == Name.size() || Name[I + 1] == ' ')) { return true; }
			}
		}
		return false;
	}
}
