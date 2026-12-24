// The rules of the settings menu: values, presets and keys. No Unreal dependency, so tools/settings can test them.
// Rows, presets and keys come from Content/Data/settings.json.
#pragma once

#include <string>
#include <utility>
#include <vector>

namespace pestset
{
	/** A console variable to set. bReset gives it back to its quality group instead. */
	struct Var
	{
		std::string name, value;
		bool bReset = false;
	};

	struct Choice
	{
		std::string id, name;
		std::vector<Var> set;
	};

	enum class Kind { Choice, Slider, Resolution };

	struct Row
	{
		std::string id, name, hint, unit;
		/** What the game does with the value, when console variables aren't enough. */
		std::string use;
		/** Sliders: the console variable that gets the number, or the sound class. */
		std::string cvar, asset;
		Kind kind = Kind::Choice;
		std::vector<Choice> choices;
		float min = 0.f, max = 1.f, step = 1.f;
		/** Shown with a plus sign and "Normal" at 0. */
		bool bSigned = false;
		/** Part of the graphics presets. */
		bool bPreset = false;
		std::string normal;
		std::string value;

		/** An Off and On choice. */
		bool IsSwitch() const { return choices.size() == 2 && choices[0].id == "Off" && choices[1].id == "On"; }
		int Index() const;
		float Number() const;
		/** The value in words, such as 80% or Medium. */
		std::string Shown() const;
	};

	struct Tab { std::string id, name; std::vector<Row> rows; };
	struct Preset { std::string id, name, hint; std::vector<std::pair<std::string, std::string>> values; };

	enum class Where { Both, Day, Arena };

	/** Something the player does with a key. The game itself always listens to `normal`. Key names are in small letters. */
	struct Action
	{
		std::string id, name, normal, key;
		Where where = Where::Both;
		int group = 0;
		bool In(bool bArena) const { return where == Where::Both || (where == Where::Arena) == bArena; }
	};

	enum class Bind { Ok, Fixed, Needed };

	class Settings
	{
	public:
		/** Reads settings.json. On failure returns false with a reason. */
		bool Load(const std::string& Json, std::string& Error);

		std::vector<Tab> tabs;
		std::vector<Preset> presets;
		std::vector<Action> actions;
		std::vector<std::string> groups;
		std::string defaultPreset, integratedPreset, arenaPawn;

		const Row* Find(const std::string& Id) const;
		/** False for a value that doesn't exist. Numbers are clamped and rounded to the row's step. */
		bool Set(const std::string& Id, const std::string& Value);
		/** To the next or previous value. Switches and lists stop at their ends. */
		bool Step(const std::string& Id, int By);
		bool IsOn(const std::string& Id) const;
		float Number(const std::string& Id) const;

		bool Use(const std::string& PresetId);
		/** Id of the preset that matches all rows, or empty after a change by hand. */
		std::string Current() const;
		/** Puts one tab back to normal, its keys included. */
		void Reset(const std::string& TabId);

		/** What a row's value sets. */
		std::vector<Var> Vars(const Row& In) const;

		/** Only what differs from normal, as Name=Value. */
		std::vector<std::string> Save() const;
		/** Starts from normal. Lines that no longer mean anything are skipped. */
		void Restore(const std::vector<std::string>& Lines);

		/** Gives an action a new key. Whatever used that key gets the old one, so nothing is left without a key. */
		Bind SetKey(const std::string& ActionId, const std::string& Key);
		const Action* FindAction(const std::string& Id) const;
		/** Who uses this key in a place that this action is used in too. */
		const Action* UserOf(const std::string& Key, const Action& For) const;
		/** The key the game should see for a pressed key. Empty: nothing. */
		std::string ToGame(const std::string& Pressed, bool bArena) const;
		/** The key to press for a key the game listens to, for hints on screen. */
		std::string ToPlayer(const std::string& GameKey, bool bArena) const;

	private:
		Row* Edit(const std::string& Id);
		bool IsFixed(const std::string& Key, Where Place) const;
		std::vector<std::string> fixedBoth, fixedDay, fixedArena;
	};

	/** True for the names of graphics chips inside a processor (Intel HD, UHD, Iris, AMD Radeon Graphics, Vega 8, 780M). */
	bool IsIntegrated(const std::string& Adapter);
}
