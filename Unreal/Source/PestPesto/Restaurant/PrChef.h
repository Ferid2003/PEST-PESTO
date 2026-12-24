// One player in the restaurant: which prompt they see, what the keys do, the open panel and the hands-on action.
// Runs on that player's own machine against the replicated View and answers with Commands for the server.
// No Unreal types, so whole shifts can be played by a script in tools/restaurant_tests.
#pragma once

#include "PrHud.h"
#include "PrSkills.h"
#include "PrView.h"

#include <string>
#include <vector>

namespace pr
{
	enum class Act : uint8_t
	{
		None, Open, EndDay, ToggleMenu, SetSpecial, StartOp, FinishSkill, CancelSkill, SetHeat, Cue, Take, AddLog, PutOut,
		StartPlate, FinishPlate, StartDrink, FinishDrink, Wash, DiscardTub, DiscardShelf, PickUp, PutBack, HandOver, Seat, TakeOrder,
		Suggest, Serve, Bread, Treat, Pay, Clear, Mop, GoodTable, LastCall, DiscardPlate, OfferElse,
		/** Put the harvest from the bag into the pantry. The game around this code carries it out. */
		Deposit,
		/** Skip the night and wake up in the morning. The game around this code turns the clock. */
		Rest
	};

	/** a is the station, party, table or item. b is the slot, step or amount. */
	struct Command { Act act = Act::None; int a = -1, b = -1; float value = 0.f; PlatingInput plate; };

	/** Server: carries out a command. Why is a sentence for the player when it can't be done. */
	bool Perform(Sim& On, int Player, const Command& Do, std::string& Why);

	enum class FocusKind : uint8_t { None, Station, Table, Party, Pass, MenuBoard, Pantry, Sign, Mate };

	/** What the player looks at. Slot is the pan on a stove or the plate on the pass. */
	struct Focus { FocusKind kind = FocusKind::None; int index = -1, slot = 0; };

	enum class Key : uint8_t { Use, Second, Third, Click, Up, Down, Left, Right, WheelUp, WheelDown, Enter, Erase, Back, Num0, Num1, Num2, Num3, Num4, Num5, Num6, Num7, Num8, Num9, Count };

	struct ChefInput
	{
		std::vector<Key> pressed;
		bool bUseHeld = false, bClickHeld = false;
		float mouseX = 0.f, mouseY = 0.f;
	};

	/** Where things are on the player's screen. Returns false when it shouldn't be drawn. Far fades distant bubbles, 1 is close. */
	class Eyes
	{
	public:
		virtual ~Eyes() = default;
		virtual bool Pan(int Station, int Slot, bool bUrgent, float& X, float& Y) const = 0;
		virtual bool Guests(int Party, float& X, float& Y, float& Near) const = 0;
		virtual bool PassPlate(int Slot, float& X, float& Y) const = 0;
		virtual bool Mate(int Player, float& X, float& Y) const = 0;
	};

	class Chef
	{
	public:
		Chef(const Data& InData, const Host& InHost) : data(InData), host(InHost) {}

		/** This player's number on the server, or -1 while it isn't known yet. */
		int player = -1;
		/** Comfort setting: more time for every hands-on action. */
		bool bEasyHands = false;

		void Update(const View& Seen, const Focus& At, const ChefInput& Input, float Seconds);
		/** Everything to send to the server since the last call. */
		std::vector<Command> Take();
		/** Shows a line in the middle of the screen. */
		void Say(const std::string& Text);
		/** Closes panels and stops the hands-on action, for example when the player is carried away. */
		void Leave();

		/** A panel or hands-on action is open, so walking, looking and the hotbar should pause. */
		bool IsBusy() const { return panel != HudPanel::None || game.IsActive(); }
		/** The body animation for what the hands are doing: Chop, Grind, Knead, Stir, Pour, Plate, Wash, Mop, Write or an empty string. */
		std::string WorkAction() const;
		void Compose(const View& Seen, const Focus& At, const Eyes& See, HudView& Out) const;

		HudPanel panel = HudPanel::None;
		SkillGame game;

	private:
		struct Offer
		{
			std::string title, note;
			std::vector<std::pair<std::string, std::string>> keys;
			/** What E, R and F send. A key with holdSeconds must be held. */
			Command use, second, third;
			/** Opens a panel instead of sending something. */
			HudPanel opens = HudPanel::None, secondOpens = HudPanel::None;
			float holdSeconds = 0.f;
			std::string holdAction;
		};

		const Data& data;
		const Host& host;
		std::vector<Command> out;
		std::string toast;
		float toastAge = 99.f;
		float held = 0.f;
		bool bHeldDone = false;
		std::string holdAction;
		float actionTime = 0.f;
		std::string shortAction;

		// Panel
		int panelStation = -1, panelParty = -1, selected = 0;
		float readTime = 0.f;
		std::vector<int> choices;
		std::string typed;
		int seenReports = -1;

		// Hands-on action
		int gameStation = -1, gameSerial = -1;
		bool bSent = false;

		Offer MakeOffer(const View& Seen, const Focus& At) const;
		void OfferStation(const View& Seen, const Focus& At, Offer& To) const;
		void OfferTable(const View& Seen, int TableIndex, Offer& To) const;
		void OfferParty(const View& Seen, const PartyView& Who, Offer& To) const;
		void Send(Act What, int A = -1, int B = -1, float Value = 0.f);
		void OpenPanel(const View& Seen, HudPanel What, const Focus& At);
		void ClosePanel();
		void UpdatePanel(const View& Seen, const ChefInput& Input, float Seconds);
		void UpdateGame(const View& Seen, const ChefInput& Input, float Seconds);
		void ListChoices(const View& Seen, StationKind Kind);
		std::string PlateMarks(const PlateView& Plate) const;
		std::string StepsText(int Item) const;
		std::string UseText(const View& Seen, int Part) const;
		std::string NeedsText(const View& Seen, const std::vector<Need>& Needs, bool bReady) const;
		bool CarriesFor(const View& Seen, const PartyView& Who) const;
		bool CanTreat(const View& Seen) const;
		int DueCue(const SlotView& Work) const;
		std::string OvenAdvice(float Temp, const OpDef* Step) const;
	};
}
