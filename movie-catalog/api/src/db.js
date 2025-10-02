const { Sequelize, DataTypes } = require('sequelize');
const logger = require('./utils/logger');

// Configuração da conexão com PostgreSQL
const sequelize = new Sequelize(process.env.DATABASE_URL, {
  dialect: 'postgres',
  dialectOptions: {
    charset: 'utf8',
    collate: 'utf8_general_ci'
  },
  logging: process.env.NODE_ENV === 'development' ? console.log : false,
  pool: {
    max: 5,
    min: 0,
    acquire: 30000,
    idle: 10000
  },
  retry: {
    max: 3
  },
  define: {
    charset: 'utf8',
    collate: 'utf8_general_ci'
  }
});

// Modelo Movie
const Movie = sequelize.define('Movie', {
  id: {
    type: DataTypes.UUID,
    defaultValue: DataTypes.UUIDV4,
    primaryKey: true
  },
  title: {
    type: DataTypes.STRING,
    allowNull: false,
    validate: {
      notEmpty: true,
      len: [1, 255]
    }
  },
  director: {
    type: DataTypes.STRING,
    allowNull: false,
    validate: {
      notEmpty: true,
      len: [1, 255]
    }
  },
  year: {
    type: DataTypes.INTEGER,
    allowNull: false,
    validate: {
      min: 1888, // Primeiro filme da história
      max: new Date().getFullYear() + 5 // Filmes futuros
    }
  },
  genre: {
    type: DataTypes.STRING,
    allowNull: false,
    validate: {
      notEmpty: true,
      len: [1, 100]
    }
  },
  rating: {
    type: DataTypes.DECIMAL(3, 1),
    allowNull: true,
    validate: {
      min: 0.0,
      max: 10.0
    }
  },
  description: {
    type: DataTypes.TEXT,
    allowNull: true
  },
  poster_url: {
    type: DataTypes.STRING,
    allowNull: true,
    validate: {
      isUrl: true
    }
  },
  duration: {
    type: DataTypes.INTEGER, // Em minutos
    allowNull: true,
    validate: {
      min: 1,
      max: 999
    }
  },
  country: {
    type: DataTypes.STRING,
    allowNull: true,
    validate: {
      len: [0, 100]
    }
  },
  language: {
    type: DataTypes.STRING,
    allowNull: true,
    validate: {
      len: [0, 50]
    }
  },
  budget: {
    type: DataTypes.BIGINT,
    allowNull: true,
    validate: {
      min: 0
    }
  },
  box_office: {
    type: DataTypes.BIGINT,
    allowNull: true,
    validate: {
      min: 0
    }
  },
  imdb_id: {
    type: DataTypes.STRING,
    allowNull: true,
    unique: true,
    validate: {
      is: /^tt\d{7,8}$/ // Formato IMDB ID
    }
  },
  created_at: {
    type: DataTypes.DATE,
    defaultValue: DataTypes.NOW
  },
  updated_at: {
    type: DataTypes.DATE,
    defaultValue: DataTypes.NOW
  }
}, {
  tableName: 'movies',
  timestamps: true,
  createdAt: 'created_at',
  updatedAt: 'updated_at',
  indexes: [
    {
      fields: ['title']
    },
    {
      fields: ['director']
    },
    {
      fields: ['year']
    },
    {
      fields: ['genre']
    },
    {
      fields: ['rating']
    },
    {
      fields: ['created_at']
    }
  ]
});

// Hooks do modelo
Movie.addHook('beforeSave', (movie, options) => {
  // Capitalize title and director
  if (movie.title) {
    movie.title = movie.title.trim();
  }
  if (movie.director) {
    movie.director = movie.director.trim();
  }
  if (movie.genre) {
    movie.genre = movie.genre.trim();
  }
});

// Método de classe para busca avançada
Movie.searchMovies = async function(query, options = {}) {
  const { page = 1, limit = 20, sortBy = 'created_at', sortOrder = 'DESC' } = options;
  const offset = (page - 1) * limit;
  
  const whereClause = {};
  
  if (query) {
    whereClause[Sequelize.Op.or] = [
      { title: { [Sequelize.Op.iLike]: `%${query}%` } },
      { director: { [Sequelize.Op.iLike]: `%${query}%` } },
      { genre: { [Sequelize.Op.iLike]: `%${query}%` } },
      { description: { [Sequelize.Op.iLike]: `%${query}%` } }
    ];
  }
  
  try {
    const result = await this.findAndCountAll({
      where: whereClause,
      limit: parseInt(limit),
      offset: parseInt(offset),
      order: [[sortBy, sortOrder.toUpperCase()]],
      attributes: {
        exclude: ['created_at', 'updated_at']
      }
    });
    
    return {
      movies: result.rows,
      totalCount: result.count,
      currentPage: parseInt(page),
      totalPages: Math.ceil(result.count / limit),
      hasNextPage: page * limit < result.count,
      hasPrevPage: page > 1
    };
  } catch (error) {
    logger.error('Error searching movies:', error);
    throw error;
  }
};

// Método de instância para formatação
Movie.prototype.toJSON = function() {
  const movie = this.get({ plain: true });
  
  // Remover campos sensíveis se necessário
  delete movie.created_at;
  delete movie.updated_at;
  
  return movie;
};

// Teste de conexão
sequelize.authenticate()
  .then(() => {
    logger.info('✅ Database connection established successfully.');
  })
  .catch(err => {
    logger.error('❌ Unable to connect to database:', err);
  });

module.exports = {
  sequelize,
  Movie
};