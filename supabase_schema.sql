-- ==========================================
-- AUTO-MARKETER SAAS: SUPABASE SQL SCHEMA
-- ==========================================

-- 1. Tabela de Perfis de Usuário (Estendendo a autenticação do Supabase)
CREATE TABLE public.profiles (
    id UUID REFERENCES auth.users(id) PRIMARY KEY,
    full_name TEXT,
    company_name TEXT,
    niche TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL
);

-- Habilitar Row Level Security (RLS)
ALTER TABLE public.profiles ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Usuários podem ver o próprio perfil" ON public.profiles FOR SELECT USING (auth.uid() = id);
CREATE POLICY "Usuários podem atualizar o próprio perfil" ON public.profiles FOR UPDATE USING (auth.uid() = id);

-- 2. Contas de Redes Sociais Conectadas
CREATE TABLE public.connected_accounts (
    id UUID DEFAULT uuid_generate_v4() PRIMARY KEY,
    user_id UUID REFERENCES public.profiles(id) ON DELETE CASCADE,
    platform TEXT NOT NULL CHECK (platform IN ('instagram', 'facebook', 'tiktok', 'linkedin')),
    account_id TEXT NOT NULL,
    access_token TEXT NOT NULL, -- Lembre-se de criptografar na aplicação real
    token_expires_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL
);

ALTER TABLE public.connected_accounts ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Acesso apenas às próprias contas" ON public.connected_accounts FOR ALL USING (auth.uid() = user_id);

-- 3. Campanhas / Estratégias (Geradas pelos Mega Prompts)
CREATE TABLE public.campaigns (
    id UUID DEFAULT uuid_generate_v4() PRIMARY KEY,
    user_id UUID REFERENCES public.profiles(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    objective TEXT NOT NULL,
    agent_used TEXT NOT NULL, -- ex: 'estrategista_vendas', 'engenheiro_alcance'
    strategy_json JSONB, -- O retorno completo da IA guardado aqui
    status TEXT DEFAULT 'active' CHECK (status IN ('active', 'completed', 'paused')),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL
);

ALTER TABLE public.campaigns ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Acesso apenas às próprias campanhas" ON public.campaigns FOR ALL USING (auth.uid() = user_id);

-- 4. Tabela de Posts Agendados (A fila de publicação)
CREATE TABLE public.scheduled_posts (
    id UUID DEFAULT uuid_generate_v4() PRIMARY KEY,
    campaign_id UUID REFERENCES public.campaigns(id) ON DELETE CASCADE,
    account_id UUID REFERENCES public.connected_accounts(id) ON DELETE CASCADE,
    caption TEXT NOT NULL,
    media_url TEXT NOT NULL,
    media_type TEXT CHECK (media_type IN ('IMAGE', 'VIDEO', 'CAROUSEL')),
    scheduled_time TIMESTAMP WITH TIME ZONE NOT NULL,
    status TEXT DEFAULT 'pending' CHECK (status IN ('pending', 'publishing', 'published', 'failed')),
    published_url TEXT,
    error_message TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL
);

ALTER TABLE public.scheduled_posts ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Acesso apenas aos próprios posts" ON public.scheduled_posts FOR ALL USING (
    EXISTS (
        SELECT 1 FROM public.campaigns c 
        WHERE c.id = scheduled_posts.campaign_id AND c.user_id = auth.uid()
    )
);

-- ==========================================
-- TRIGGERS PARA AUTOMAÇÃO
-- ==========================================
-- Trigger para criar perfil automaticamente quando um usuário se cadastra
CREATE OR REPLACE FUNCTION public.handle_new_user()
RETURNS trigger AS $$
BEGIN
  INSERT INTO public.profiles (id, full_name)
  VALUES (new.id, new.raw_user_meta_data->>'full_name');
  RETURN new;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

CREATE TRIGGER on_auth_user_created
  AFTER INSERT ON auth.users
  FOR EACH ROW EXECUTE PROCEDURE public.handle_new_user();
