// Small JSON reader for the restaurant core. No Unreal dependency, so the core also builds in tools/restaurant_tests.
#pragma once

#include <cctype>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <utility>
#include <vector>

namespace pr
{
	class Json
	{
	public:
		enum class Type { Null, Bool, Number, String, Array, Object };

		Type type = Type::Null;
		double number = 0.0;
		std::string text;
		std::vector<Json> items;
		/** Names of an object's fields. The value of keys[N] is items[N]. */
		std::vector<std::string> keys;

		bool IsNull() const { return type == Type::Null; }

		/** Field by name. Returns a shared null value when it is missing. */
		const Json& operator[](const char* Key) const
		{
			for (size_t Index = 0; Index < keys.size(); ++Index)
			{
				if (keys[Index] == Key) { return items[Index]; }
			}
			static const Json Missing;
			return Missing;
		}

		double Num(double Fallback = 0.0) const { return (type == Type::Number || type == Type::Bool) ? number : Fallback; }
		float F(float Fallback = 0.f) const { return static_cast<float>(Num(Fallback)); }
		int I(int Fallback = 0) const { return static_cast<int>(Num(Fallback)); }
		bool B() const { return Num() != 0.0; }
		const std::string& Str() const { return text; }

		/** Parses Source. On failure returns false and leaves a short reason in Error. */
		static bool Parse(const std::string& Source, Json& Out, std::string& Error)
		{
			const char* P = Source.c_str();
			const char* const End = P + Source.size();
			if (!Value(P, End, Out, 0)) { Error = "Bad JSON near byte " + std::to_string(P - Source.c_str()); return false; }
			Skip(P, End);
			if (P != End) { Error = "Text after the JSON value at byte " + std::to_string(P - Source.c_str()); return false; }
			return true;
		}

		static std::string Quote(const std::string& In)
		{
			std::string Out = "\"";
			for (const char C : In)
			{
				if (C == '"' || C == '\\') { Out += '\\'; Out += C; }
				else if (C == '\n') { Out += "\\n"; }
				else { Out += C; }
			}
			return Out + "\"";
		}

	private:
		static void Skip(const char*& P, const char* End)
		{
			while (P < End && std::isspace(static_cast<unsigned char>(*P))) { ++P; }
		}

		static bool Word(const char*& P, const char* End, const char* Expected)
		{
			const char* Q = P;
			for (; *Expected; ++Expected, ++Q)
			{
				if (Q >= End || *Q != *Expected) { return false; }
			}
			P = Q;
			return true;
		}

		static void AppendUtf8(std::string& Out, unsigned Code)
		{
			if (Code < 0x80) { Out += static_cast<char>(Code); }
			else if (Code < 0x800) { Out += static_cast<char>(0xC0 | (Code >> 6)); Out += static_cast<char>(0x80 | (Code & 0x3F)); }
			else { Out += static_cast<char>(0xE0 | (Code >> 12)); Out += static_cast<char>(0x80 | ((Code >> 6) & 0x3F)); Out += static_cast<char>(0x80 | (Code & 0x3F)); }
		}

		static bool QuotedText(const char*& P, const char* End, std::string& Out)
		{
			if (P >= End || *P != '"') { return false; }
			for (++P; P < End && *P != '"'; ++P)
			{
				if (*P != '\\') { Out += *P; continue; }
				if (++P >= End) { return false; }
				switch (*P)
				{
				case 'n': Out += '\n'; break;
				case 't': Out += '\t'; break;
				case 'r': Out += '\r'; break;
				case 'b': Out += '\b'; break;
				case 'f': Out += '\f'; break;
				case 'u':
				{
					if (End - P < 5) { return false; }
					const std::string Hex(P + 1, P + 5);
					AppendUtf8(Out, static_cast<unsigned>(std::strtoul(Hex.c_str(), nullptr, 16)));
					P += 4;
					break;
				}
				default: Out += *P; break;
				}
			}
			if (P >= End) { return false; }
			++P;
			return true;
		}

		static bool Value(const char*& P, const char* End, Json& Out, int Depth)
		{
			Skip(P, End);
			if (P >= End || Depth > 32) { return false; }
			if (*P == '{' || *P == '[')
			{
				const bool bObject = *P == '{';
				const char Close = bObject ? '}' : ']';
				Out.type = bObject ? Type::Object : Type::Array;
				++P;
				Skip(P, End);
				if (P < End && *P == Close) { ++P; return true; }
				while (P < End)
				{
					std::string Key;
					if (bObject)
					{
						Skip(P, End);
						if (!QuotedText(P, End, Key)) { return false; }
						Skip(P, End);
						if (P >= End || *P != ':') { return false; }
						++P;
					}
					Json Child;
					if (!Value(P, End, Child, Depth + 1)) { return false; }
					if (bObject) { Out.keys.push_back(std::move(Key)); }
					Out.items.push_back(std::move(Child));
					Skip(P, End);
					if (P >= End) { return false; }
					if (*P == Close) { ++P; return true; }
					if (*P != ',') { return false; }
					++P;
				}
				return false;
			}
			if (*P == '"') { Out.type = Type::String; return QuotedText(P, End, Out.text); }
			if (Word(P, End, "true")) { Out.type = Type::Bool; Out.number = 1.0; return true; }
			if (Word(P, End, "false")) { Out.type = Type::Bool; return true; }
			if (Word(P, End, "null")) { return true; }
			char* Stop = nullptr;
			Out.number = std::strtod(P, &Stop);
			if (Stop == P) { return false; }
			Out.type = Type::Number;
			P = Stop;
			return true;
		}
	};
}
