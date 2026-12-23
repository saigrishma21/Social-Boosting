
import React, { useEffect, useState } from "react";
import {
  Alert,
  Image,
  Platform,
  SafeAreaView,
  ScrollView,
  StatusBar,
  StyleSheet,
  Text,
  TouchableOpacity,
  View
} from "react-native";
import { LinearGradient } from "expo-linear-gradient";
import { StatusBar as ExpoStatusBar } from "expo-status-bar";
import { Ionicons } from "@expo/vector-icons";

const API =
  process.env.EXPO_PUBLIC_API_URL ||
  (Platform.OS === "android"
    ? "http://10.0.2.2:8000"
    : "http://127.0.0.1:8000");

type Metric = {
  label: string;
  value: string;
  delta: string;
  icon: string;
};

const metrics: Metric[] = [
  { label: "Total followers", value: "12.5K", delta: "+8.2% this month", icon: "people" },
  { label: "Content views", value: "85.2K", delta: "+12.4% this month", icon: "eye" },
  { label: "Likes & reactions", value: "8.4K", delta: "+5.7% this month", icon: "heart" },
  { label: "Engagement rate", value: "6.8%", delta: "+1.3% this month", icon: "trending-up" }
];

const platforms = [
  { name: "YouTube", sub: "Video views & subscribers", color: "#ff4757", icon: "logo-youtube" as const },
  { name: "Instagram", sub: "Reels, posts & reach", color: "#e66ac3", icon: "logo-instagram" as const },
  { name: "Facebook", sub: "Page reach & engagement", color: "#5b8cff", icon: "logo-facebook" as const }
];

export default function App() {
  const [tab, setTab] = useState("Overview");
  const [apiStatus, setApiStatus] = useState("Checking API…");

  useEffect(() => {
    fetch(`${API}/health`)
      .then(r => r.json())
      .then(d =>
        setApiStatus(
          d.status === "healthy" ? "API online" : "API unavailable"
        )
      )
      .catch(() => setApiStatus("API offline — start backend"));
  }, []);

  const notifyConnect = (name: string) =>
    Alert.alert(
      `Connect ${name}`,
      "Official account connection is planned but not activated yet. It will use platform OAuth and approved API permissions. Never enter your social-media password here.",
      [{ text: "Got it" }]
    );

  const showTool = (name: string) =>
    Alert.alert(
      name,
      "This module is part of the SocialBoost roadmap. The current build is a starter prototype."
    );

  const nav = ["Overview", "Accounts", "Growth AI", "Campaigns"];

  return (
    <SafeAreaView style={s.safe}>
      <ExpoStatusBar style="light" />
      <StatusBar barStyle="light-content" backgroundColor="#090d1a" />

      <ScrollView contentContainerStyle={s.container}>

        {/* Official SocialBoost branding */}
        <View style={s.top}>
          <Image
            source={require("./socialboost-logo.png")}
            style={s.brandLogo}
            resizeMode="contain"
            accessibilityLabel="SocialBoost - Your Social Growth, In One Place"
          />

          <TouchableOpacity
            style={s.avatar}
            onPress={() => showTool("Your profile")}
          >
            <Ionicons name="person" size={20} color="#d8ccff" />
          </TouchableOpacity>
        </View>

        {/* Creator workspace */}
        <LinearGradient
          colors={["#30205f", "#17254c", "#111a32"]}
          style={s.hero}
        >
          <Text style={s.eyebrow}>YOUR CREATOR WORKSPACE</Text>

          <Text style={s.heroTitle}>
            Grow with{"\n"}purpose.
          </Text>

          <Text style={s.heroText}>
            Understand your audience, improve your content and manage campaigns across platforms.
          </Text>

          <View style={s.apiPill}>
            <View
              style={[
                s.dot,
                {
                  backgroundColor:
                    apiStatus === "API online" ? "#4ade80" : "#fbbf24"
                }
              ]}
            />
            <Text style={s.apiText}>{apiStatus}</Text>
          </View>
        </LinearGradient>

        {/* Navigation */}
        <View style={s.nav}>
          {nav.map(n => (
            <TouchableOpacity
              key={n}
              onPress={() =>
                n === "Overview"
                  ? setTab(n)
                  : (setTab(n), showTool(n))
              }
              style={[s.navItem, tab === n && s.navActive]}
            >
              <Text
                style={[
                  s.navText,
                  tab === n && s.navTextActive
                ]}
              >
                {n}
              </Text>
            </TouchableOpacity>
          ))}
        </View>

        {/* Performance */}
        <View style={s.sectionHead}>
          <View>
            <Text style={s.sectionTitle}>Your performance</Text>
            <Text style={s.muted}>
              Demo metrics · connect accounts for real data
            </Text>
          </View>

          <TouchableOpacity onPress={() => showTool("Analytics")}>
            <Ionicons
              name="ellipsis-horizontal"
              size={22}
              color="#9ca3af"
            />
          </TouchableOpacity>
        </View>

        <View style={s.metricGrid}>
          {metrics.map(m => (
            <View key={m.label} style={s.metric}>
              <View style={s.metricIcon}>
                <Ionicons
                  name={m.icon as any}
                  size={19}
                  color="#b9a4ff"
                />
              </View>

              <Text style={s.metricLabel}>{m.label}</Text>
              <Text style={s.metricValue}>{m.value}</Text>
              <Text style={s.metricDelta}>{m.delta}</Text>
            </View>
          ))}
        </View>

        {/* Social accounts */}
        <View style={s.sectionHead}>
          <View>
            <Text style={s.sectionTitle}>Social accounts</Text>
            <Text style={s.muted}>Connect your creator profiles</Text>
          </View>
        </View>

        {platforms.map(p => (
          <View key={p.name} style={s.platform}>
            <View
              style={[
                s.platformIcon,
                { backgroundColor: p.color + "22" }
              ]}
            >
              <Ionicons
                name={p.icon}
                size={25}
                color={p.color}
              />
            </View>

            <View style={{ flex: 1 }}>
              <Text style={s.platformName}>{p.name}</Text>
              <Text style={s.muted}>{p.sub}</Text>
            </View>

            <TouchableOpacity
              style={s.connect}
              onPress={() => notifyConnect(p.name)}
            >
              <Text style={s.connectText}>Connect</Text>
            </TouchableOpacity>
          </View>
        ))}

        {/* Growth toolkit */}
        <View style={s.sectionHead}>
          <View>
            <Text style={s.sectionTitle}>Growth toolkit</Text>
            <Text style={s.muted}>Practical tools for better content</Text>
          </View>
        </View>

        <View style={s.toolGrid}>
          {[
            ["sparkles", "AI caption ideas"],
            ["pricetag", "Hashtag helper"],
            ["calendar", "Content planner"],
            ["megaphone", "Campaign tracker"]
          ].map(([icon, name]) => (
            <TouchableOpacity
              key={name}
              style={s.tool}
              onPress={() => showTool(name)}
            >
              <Ionicons
                name={icon as any}
                size={22}
                color="#b9a4ff"
              />
              <Text style={s.toolText}>{name}</Text>
              <Ionicons
                name="arrow-forward"
                size={15}
                color="#777f99"
              />
            </TouchableOpacity>
          ))}
        </View>

        <Text style={s.footer}>
          SocialBoost v1.0 · Demo dashboard · No artificial engagement
        </Text>

      </ScrollView>
    </SafeAreaView>
  );
}

const s = StyleSheet.create({
  safe: {
    flex: 1,
    backgroundColor: "#090d1a"
  },
  container: {
    padding: 20,
    paddingBottom: 40
  },
  top: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    marginBottom: 22
  },
  brandLogo: {
    width: 112,
    height: 112
  },
  avatar: {
    width: 42,
    height: 42,
    borderRadius: 15,
    backgroundColor: "#202642",
    alignItems: "center",
    justifyContent: "center"
  },
  hero: {
    borderRadius: 24,
    padding: 23,
    marginBottom: 20
  },
  eyebrow: {
    color: "#c4b5fd",
    fontSize: 10,
    fontWeight: "800",
    letterSpacing: 1.7
  },
  heroTitle: {
    color: "#fff",
    fontSize: 37,
    fontWeight: "900",
    lineHeight: 42,
    marginTop: 12
  },
  heroText: {
    color: "#d1d5e5",
    fontSize: 13,
    lineHeight: 20,
    marginTop: 10,
    maxWidth: 300
  },
  apiPill: {
    alignSelf: "flex-start",
    flexDirection: "row",
    alignItems: "center",
    backgroundColor: "#ffffff18",
    paddingHorizontal: 10,
    paddingVertical: 7,
    borderRadius: 20,
    marginTop: 17
  },
  dot: {
    width: 7,
    height: 7,
    borderRadius: 5,
    marginRight: 7
  },
  apiText: {
    color: "#e5e7eb",
    fontSize: 10
  },
  nav: {
    flexDirection: "row",
    backgroundColor: "#141a2c",
    padding: 5,
    borderRadius: 14,
    marginBottom: 25
  },
  navItem: {
    flex: 1,
    paddingVertical: 10,
    alignItems: "center",
    borderRadius: 10
  },
  navActive: {
    backgroundColor: "#30265a"
  },
  navText: {
    fontSize: 10,
    color: "#929bb4",
    fontWeight: "600"
  },
  navTextActive: {
    color: "#d9ccff"
  },
  sectionHead: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    marginTop: 8,
    marginBottom: 13
  },
  sectionTitle: {
    fontSize: 18,
    color: "#fff",
    fontWeight: "800"
  },
  muted: {
    fontSize: 11,
    color: "#858da5",
    marginTop: 4
  },
  metricGrid: {
    flexDirection: "row",
    flexWrap: "wrap",
    justifyContent: "space-between",
    marginBottom: 23
  },
  metric: {
    width: "48.3%",
    backgroundColor: "#141a2c",
    borderWidth: 1,
    borderColor: "#252d46",
    borderRadius: 17,
    padding: 14,
    marginBottom: 10
  },
  metricIcon: {
    width: 34,
    height: 34,
    borderRadius: 11,
    backgroundColor: "#30265a",
    alignItems: "center",
    justifyContent: "center"
  },
  metricLabel: {
    color: "#9ba3b8",
    fontSize: 10,
    marginTop: 13
  },
  metricValue: {
    color: "#fff",
    fontSize: 25,
    fontWeight: "900",
    marginTop: 4
  },
  metricDelta: {
    color: "#65d6a1",
    fontSize: 9,
    marginTop: 5
  },
  platform: {
    flexDirection: "row",
    alignItems: "center",
    backgroundColor: "#141a2c",
    borderWidth: 1,
    borderColor: "#252d46",
    padding: 13,
    borderRadius: 16,
    marginBottom: 10
  },
  platformIcon: {
    width: 45,
    height: 45,
    borderRadius: 14,
    alignItems: "center",
    justifyContent: "center",
    marginRight: 12
  },
  platformName: {
    color: "#fff",
    fontSize: 14,
    fontWeight: "800"
  },
  connect: {
    backgroundColor: "#30265a",
    paddingHorizontal: 13,
    paddingVertical: 9,
    borderRadius: 10
  },
  connectText: {
    color: "#d8ccff",
    fontSize: 11,
    fontWeight: "800"
  },
  toolGrid: {
    flexDirection: "row",
    flexWrap: "wrap",
    justifyContent: "space-between"
  },
  tool: {
    width: "48.3%",
    backgroundColor: "#141a2c",
    borderWidth: 1,
    borderColor: "#252d46",
    padding: 14,
    borderRadius: 15,
    marginBottom: 10,
    minHeight: 85,
    justifyContent: "space-between"
  },
  toolText: {
    color: "#e6e8f1",
    fontSize: 11,
    fontWeight: "700",
    marginTop: 9
  },
  footer: {
    textAlign: "center",
    color: "#69728b",
    fontSize: 10,
    marginTop: 20
  }
});
