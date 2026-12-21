export type Json =
  | string
  | number
  | boolean
  | null
  | { [key: string]: Json | undefined }
  | Json[]

export type Database = {
  // Allows to automatically instantiate createClient with right options
  // instead of createClient<Database, { PostgrestVersion: 'XX' }>(URL, KEY)
  __InternalSupabase: {
    PostgrestVersion: "17.2"
  }
  public: {
    Tables: {
      journeys: {
        Row: {
          activity_date: string
          activity_type: string
          created_at: string
          id: string
          note: string | null
          reflection_id: string | null
          user_id: string
        }
        ComputedFields: never
        Insert: {
          activity_date?: string
          activity_type: string
          created_at?: string
          id?: string
          note?: string | null
          reflection_id?: string | null
          user_id: string
        }
        Update: {
          activity_date?: string
          activity_type?: string
          created_at?: string
          id?: string
          note?: string | null
          reflection_id?: string | null
          user_id?: string
        }
        Relationships: [
          {
            foreignKeyName: "journeys_reflection_id_fkey"
            columns: ["reflection_id"]
            isOneToOne: false
            referencedRelation: "reflections"
            referencedColumns: ["id"]
          },
        ]
      }
      quran_verses: {
        Row: {
          arabic_text: string
          created_at: string
          dataset_version: string
          id: string
          is_verified: boolean
          surah_name: string
          surah_number: number
          translation: string
          translation_source: string
          verified_at: string | null
          verse_number: number
        }
        ComputedFields: never
        Insert: {
          arabic_text: string
          created_at?: string
          dataset_version: string
          id?: string
          is_verified?: boolean
          surah_name: string
          surah_number: number
          translation: string
          translation_source: string
          verified_at?: string | null
          verse_number: number
        }
        Update: {
          arabic_text?: string
          created_at?: string
          dataset_version?: string
          id?: string
          is_verified?: boolean
          surah_name?: string
          surah_number?: number
          translation?: string
          translation_source?: string
          verified_at?: string | null
          verse_number?: number
        }
        Relationships: []
      }
      reflection_verses: {
        Row: {
          reflection_id: string
          verse_id: string
        }
        ComputedFields: never
        Insert: {
          reflection_id: string
          verse_id: string
        }
        Update: {
          reflection_id?: string
          verse_id?: string
        }
        Relationships: [
          {
            foreignKeyName: "reflection_verses_reflection_id_fkey"
            columns: ["reflection_id"]
            isOneToOne: false
            referencedRelation: "reflections"
            referencedColumns: ["id"]
          },
          {
            foreignKeyName: "reflection_verses_verse_id_fkey"
            columns: ["verse_id"]
            isOneToOne: false
            referencedRelation: "quran_verses"
            referencedColumns: ["id"]
          },
        ]
      }
      reflections: {
        Row: {
          content: string
          created_at: string
          id: string
          model_name: string | null
          prompt_version: string
          reflection_question: string
          story_id: string
          theme_code: string
          title: string
          user_id: string
        }
        ComputedFields: never
        Insert: {
          content: string
          created_at?: string
          id?: string
          model_name?: string | null
          prompt_version?: string
          reflection_question: string
          story_id: string
          theme_code: string
          title: string
          user_id: string
        }
        Update: {
          content?: string
          created_at?: string
          id?: string
          model_name?: string | null
          prompt_version?: string
          reflection_question?: string
          story_id?: string
          theme_code?: string
          title?: string
          user_id?: string
        }
        Relationships: [
          {
            foreignKeyName: "reflections_story_id_fkey"
            columns: ["story_id"]
            isOneToOne: true
            referencedRelation: "stories"
            referencedColumns: ["id"]
          },
          {
            foreignKeyName: "reflections_theme_code_fkey"
            columns: ["theme_code"]
            isOneToOne: false
            referencedRelation: "themes"
            referencedColumns: ["code"]
          },
        ]
      }
      stories: {
        Row: {
          created_at: string
          id: string
          status: string
          story_text: string
          user_id: string
        }
        ComputedFields: never
        Insert: {
          created_at?: string
          id?: string
          status?: string
          story_text: string
          user_id: string
        }
        Update: {
          created_at?: string
          id?: string
          status?: string
          story_text?: string
          user_id?: string
        }
        Relationships: []
      }
      themes: {
        Row: {
          code: string
          created_at: string
          description: string | null
          id: string
          name: string
        }
        ComputedFields: never
        Insert: {
          code: string
          created_at?: string
          description?: string | null
          id?: string
          name: string
        }
        Update: {
          code?: string
          created_at?: string
          description?: string | null
          id?: string
          name?: string
        }
        Relationships: []
      }
      verse_sources: {
        Row: {
          created_at: string
          edition: string | null
          excerpt: string | null
          id: string
          license_info: string | null
          reference: string
          source_name: string
          source_type: string
          verified: boolean
          verified_at: string | null
          verse_id: string
        }
        ComputedFields: never
        Insert: {
          created_at?: string
          edition?: string | null
          excerpt?: string | null
          id?: string
          license_info?: string | null
          reference: string
          source_name: string
          source_type: string
          verified?: boolean
          verified_at?: string | null
          verse_id: string
        }
        Update: {
          created_at?: string
          edition?: string | null
          excerpt?: string | null
          id?: string
          license_info?: string | null
          reference?: string
          source_name?: string
          source_type?: string
          verified?: boolean
          verified_at?: string | null
          verse_id?: string
        }
        Relationships: [
          {
            foreignKeyName: "verse_sources_verse_id_fkey"
            columns: ["verse_id"]
            isOneToOne: false
            referencedRelation: "quran_verses"
            referencedColumns: ["id"]
          },
        ]
      }
      verse_themes: {
        Row: {
          relevance_note: string | null
          reviewed: boolean
          theme_id: string
          verse_id: string
        }
        ComputedFields: never
        Insert: {
          relevance_note?: string | null
          reviewed?: boolean
          theme_id: string
          verse_id: string
        }
        Update: {
          relevance_note?: string | null
          reviewed?: boolean
          theme_id?: string
          verse_id?: string
        }
        Relationships: [
          {
            foreignKeyName: "verse_themes_theme_id_fkey"
            columns: ["theme_id"]
            isOneToOne: false
            referencedRelation: "themes"
            referencedColumns: ["id"]
          },
          {
            foreignKeyName: "verse_themes_verse_id_fkey"
            columns: ["verse_id"]
            isOneToOne: false
            referencedRelation: "quran_verses"
            referencedColumns: ["id"]
          },
        ]
      }
    }
    Views: {
      [_ in never]: never
    }
    Functions: {
      [_ in never]: never
    }
    Enums: {
      [_ in never]: never
    }
    CompositeTypes: {
      [_ in never]: never
    }
  }
}

type DatabaseWithoutInternals = Omit<Database, "__InternalSupabase">

type DefaultSchema = DatabaseWithoutInternals[Extract<keyof Database, "public">]

export type Tables<
  DefaultSchemaTableNameOrOptions extends
    | keyof (DefaultSchema["Tables"] & DefaultSchema["Views"])
    | { schema: keyof DatabaseWithoutInternals },
  TableName extends (DefaultSchemaTableNameOrOptions extends {
    schema: keyof DatabaseWithoutInternals
  }
    ? keyof (DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Tables"] &
        DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Views"])
    : never) = never,
> = DefaultSchemaTableNameOrOptions extends {
  schema: keyof DatabaseWithoutInternals
}
  ? (DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Tables"] &
      DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Views"])[TableName] extends {
      Row: infer R
    }
    ? R
    : never
  : DefaultSchemaTableNameOrOptions extends keyof (DefaultSchema["Tables"] &
        DefaultSchema["Views"])
    ? (DefaultSchema["Tables"] &
        DefaultSchema["Views"])[DefaultSchemaTableNameOrOptions] extends {
        Row: infer R
      }
      ? R
      : never
    : never

export type TablesInsert<
  DefaultSchemaTableNameOrOptions extends
    | keyof DefaultSchema["Tables"]
    | { schema: keyof DatabaseWithoutInternals },
  TableName extends (DefaultSchemaTableNameOrOptions extends {
    schema: keyof DatabaseWithoutInternals
  }
    ? keyof DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Tables"]
    : never) = never,
> = DefaultSchemaTableNameOrOptions extends {
  schema: keyof DatabaseWithoutInternals
}
  ? DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Tables"][TableName] extends {
      Insert: infer I
    }
    ? I
    : never
  : DefaultSchemaTableNameOrOptions extends keyof DefaultSchema["Tables"]
    ? DefaultSchema["Tables"][DefaultSchemaTableNameOrOptions] extends {
        Insert: infer I
      }
      ? I
      : never
    : never

export type TablesUpdate<
  DefaultSchemaTableNameOrOptions extends
    | keyof DefaultSchema["Tables"]
    | { schema: keyof DatabaseWithoutInternals },
  TableName extends (DefaultSchemaTableNameOrOptions extends {
    schema: keyof DatabaseWithoutInternals
  }
    ? keyof DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Tables"]
    : never) = never,
> = DefaultSchemaTableNameOrOptions extends {
  schema: keyof DatabaseWithoutInternals
}
  ? DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Tables"][TableName] extends {
      Update: infer U
    }
    ? U
    : never
  : DefaultSchemaTableNameOrOptions extends keyof DefaultSchema["Tables"]
    ? DefaultSchema["Tables"][DefaultSchemaTableNameOrOptions] extends {
        Update: infer U
      }
      ? U
      : never
    : never

export type Enums<
  DefaultSchemaEnumNameOrOptions extends
    | keyof DefaultSchema["Enums"]
    | { schema: keyof DatabaseWithoutInternals },
  EnumName extends (DefaultSchemaEnumNameOrOptions extends {
    schema: keyof DatabaseWithoutInternals
  }
    ? keyof DatabaseWithoutInternals[DefaultSchemaEnumNameOrOptions["schema"]]["Enums"]
    : never) = never,
> = DefaultSchemaEnumNameOrOptions extends {
  schema: keyof DatabaseWithoutInternals
}
  ? DatabaseWithoutInternals[DefaultSchemaEnumNameOrOptions["schema"]]["Enums"][EnumName]
  : DefaultSchemaEnumNameOrOptions extends keyof DefaultSchema["Enums"]
    ? DefaultSchema["Enums"][DefaultSchemaEnumNameOrOptions]
    : never

export type CompositeTypes<
  PublicCompositeTypeNameOrOptions extends
    | keyof DefaultSchema["CompositeTypes"]
    | { schema: keyof DatabaseWithoutInternals },
  CompositeTypeName extends (PublicCompositeTypeNameOrOptions extends {
    schema: keyof DatabaseWithoutInternals
  }
    ? keyof DatabaseWithoutInternals[PublicCompositeTypeNameOrOptions["schema"]]["CompositeTypes"]
    : never) = never,
> = PublicCompositeTypeNameOrOptions extends {
  schema: keyof DatabaseWithoutInternals
}
  ? DatabaseWithoutInternals[PublicCompositeTypeNameOrOptions["schema"]]["CompositeTypes"][CompositeTypeName]
  : PublicCompositeTypeNameOrOptions extends keyof DefaultSchema["CompositeTypes"]
    ? DefaultSchema["CompositeTypes"][PublicCompositeTypeNameOrOptions]
    : never

export const Constants = {
  public: {
    Enums: {},
  },
} as const
