from agent.collecte import collecter

if __name__ == "__main__":
    offres = collecter(limite=20)
    print(len(offres), "offres enregistrées")