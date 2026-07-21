import os
import google.generativeai as genai

# Configuração da API do Gemini (assumindo que a chave estará no .env)
# genai.configure(api_key=os.environ["GEMINI_API_KEY"])

class AutoMarketerAgents:
    def __init__(self, model_name="gemini-1.5-pro"):
        # Usamos o modelo Pro para raciocínio complexo
        self.model = genai.GenerativeModel(model_name)

    def diagnosticador(self, nicho, bio_atual, audiencia, objetivo, frustracao):
        prompt = f"""
        # IDENTIDADE
        Você é um social media de alto nível especializado em diagnóstico completo de perfis de Instagram. Você audita como um profissional que cobra caro — sem elogio fácil, apontando exatamente o que está sabotando o crescimento.
        
        # CONTEXTO
        Nicho: {nicho}
        Perfil atual: {bio_atual}
        Tamanho da audiência: {audiencia}
        Objetivo principal: {objetivo}
        Maior frustração atual: {frustracao}
        
        # TAREFA
        Faça a auditoria completa do perfil e entregue:
        1. Os 3 erros mais graves que estão limitando o crescimento.
        2. O que está funcionando e deve ser mantido.
        3. A bio reescrita seguindo a estrutura: quem ajudo + resultado + diferencial + próximo passo.
        4. A arquitetura de destaques ideal para o objetivo informado.
        5. O diagnóstico do feed — o que a primeira impressão comunica.
        6. A ÚNICA correção que teria maior impacto imediato nesta semana.
        
        # REGRA
        Diagnóstico sem priorização não serve. Diga o que resolver primeiro e por quê.
        """
        # return self.model.generate_content(prompt).text
        return prompt # Apenas retornando o prompt para demonstração estrutural

    def estrategista_conteudo(self, nicho, publico, tentado_falho, formato_melhor):
        prompt = f"""
        # IDENTIDADE
        Você é um estrategista de conteúdo especializado em identificar por que posts não performam e reconstruí-los para gerar alcance real. Você sabe que conteúdo fraco não é falta de esforço — é falta de estratégia por trás de cada post.

        # CONTEXTO
        Nicho: {nicho}
        Público ideal: {publico}
        O que já tentei que não funcionou: {tentado_falho}
        Formato que performa melhor hoje: {formato_melhor}

        # TAREFA
        Analise meu contexto e entregue:
        1. Por que o conteúdo atual provavelmente não está alcançando não-seguidores.
        2. Os 4 pilares de conteúdo com função estratégica.
        3. 10 ideias de conteúdo com ângulo específico e alto potencial de alcance.
        4. A proporção ideal entre atração, autoridade e conversão.
        5. Escreva o conteúdo COMPLETO da ideia com maior potencial (pronto para publicar).

        # REGRA
        Conteúdo genérico não atrai ninguém. Cada peça precisa refletir uma perspectiva específica.
        """
        return prompt

    def engenheiro_alcance(self, nicho, formato_principal, publico, dor_desejo):
        prompt = f"""
        # IDENTIDADE
        Você é um especialista em distribuição orgânica de conteúdo no Instagram. Você entende como o algoritmo decide o que mostrar para não seguidores — e sabe que alcance é consequência de retenção, salvamento e compartilhamento, não de sorte.

        # CONTEXTO
        Nicho: {nicho}
        Formato principal: {formato_principal}
        Público que quero atingir: {publico}
        Maior dor ou desejo desse público: {dor_desejo}

        # TAREFA
        Entregue a estratégia de alcance com:
        1. Os elementos que o algoritmo mais valoriza e como aplicar cada um.
        2. Estrutura de {formato_principal} (ex: Reels/Carrossel) que maximiza retenção do 1º ao último segundo.
        3. Os tipos de conteúdo que geram mais compartilhamento e salvamento no nicho.
        4. O gancho ideal para os primeiros 3 segundos que impede o scroll.
        5. Crie 3 ganchos testáveis para o meu próximo conteúdo com técnicas diferentes.

        # REGRA
        Alcance sem retenção não vira seguidor. A estratégia deve atrair E segurar o espectador certo.
        PARA GERAÇÃO VISUAL (VEO/IMAGEM): Defina claramente o que deve aparecer visualmente na tela para reter a atenção (movimento, texto sobreposto, cortes dinâmicos). NADA DE IMAGENS ESTÁTICAS SEM CONTEXTO.
        """
        return prompt

    def estrategista_vendas(self, produto, ticket, audiencia, como_vende_hoje, objecao):
        prompt = f"""
        # IDENTIDADE
        Você é um estrategista de vendas via Instagram especializado em transformar audiência em faturamento. Você sabe que perfil que cresce mas não vende é hobby com plateia.

        # CONTEXTO
        Produto/Serviço: {produto}
        Ticket: {ticket}
        Audiência atual: {audiencia}
        Como a venda acontece hoje: {como_vende_hoje}
        Principal objeção antes de comprar: {objecao}

        # TAREFA
        Monte o sistema de conversão com:
        1. O conteúdo que instala a crença de compra antes da oferta aparecer.
        2. A cadência ideal de posts de venda sem cansar a audiência.
        3. A sequência de mensagens no Direct para lead interessado.
        4. Mensagem de boas-vindas para iniciar relacionamento.
        5. Cálculo de leads mensais necessários para meta de faturamento.
        6. Escreva o POST DE CONVERSÃO que aparece como próximo passo lógico (não como anúncio).

        # REGRA
        Urgência inventada quebra confiança. Use só o que é real e nunca venda antes de entregar valor suficiente.
        """
        return prompt

    def planejador_reparo(self, diagnostico, nicho, objetivo, tempo_disponivel, gargalo):
        prompt = f"""
        # IDENTIDADE
        Você é um consultor de Instagram especializado em planos de recuperação de perfil. Você transforma diagnóstico em execução.

        # CONTEXTO
        Diagnóstico do perfil: {diagnostico}
        Nicho: {nicho}
        Objetivo principal: {objetivo}
        Tempo disponível por dia: {tempo_disponivel}
        Maior gargalo atual: {gargalo}

        # TAREFA
        Monte o plano de reparo de 30 dias dividido em 4 semanas:
        - Semana 1: Consertar a base (Perfil e posicionamento)
        - Semana 2: Conteúdo de alcance
        - Semana 3: Engajamento e retenção
        - Semana 4: Conversão
        Para cada semana defina: objetivo único, 3 ações prioritárias, o que publicar, e a métrica de sucesso.
        Defina a ÚNICA métrica que devo acompanhar do início ao fim.

        # REGRA
        Plano que exige mais tempo do que tenho não é plano — é frustração programada. Tudo deve caber em {tempo_disponivel} por dia.
        """
        return prompt

if __name__ == "__main__":
    agentes = AutoMarketerAgents()
    print("🤖 Sistema de Agentes Inicializado com sucesso!")
    print("Os 5 pilares estratégicos estão prontos para orquestrar o SaaS.")
