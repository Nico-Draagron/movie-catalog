const express = require('express');
const Joi = require('joi');
const { Movie } = require('../db');
const logger = require('../utils/logger');

const router = express.Router();

// Schemas de validação
const movieSchema = Joi.object({
  title: Joi.string().min(1).max(255).required(),
  director: Joi.string().min(1).max(255).required(),
  year: Joi.number().integer().min(1888).max(new Date().getFullYear() + 5).required(),
  genre: Joi.string().min(1).max(100).required(),
  rating: Joi.number().min(0).max(10).optional(),
  description: Joi.string().max(2000).optional(),
  poster_url: Joi.string().uri().optional(),
  duration: Joi.number().integer().min(1).max(999).optional(),
  country: Joi.string().max(100).optional(),
  language: Joi.string().max(50).optional(),
  budget: Joi.number().integer().min(0).optional(),
  box_office: Joi.number().integer().min(0).optional(),
  imdb_id: Joi.string().pattern(/^tt\d{7,8}$/).optional()
});

const updateMovieSchema = movieSchema.fork(
  ['title', 'director', 'year', 'genre'], 
  schema => schema.optional()
);

const querySchema = Joi.object({
  page: Joi.number().integer().min(1).default(1),
  limit: Joi.number().integer().min(1).max(100).default(20),
  sortBy: Joi.string().valid('title', 'director', 'year', 'rating', 'created_at').default('created_at'),
  sortOrder: Joi.string().valid('ASC', 'DESC').default('DESC'),
  search: Joi.string().max(255).optional(),
  genre: Joi.string().max(100).optional(),
  year: Joi.number().integer().optional(),
  minRating: Joi.number().min(0).max(10).optional(),
  maxRating: Joi.number().min(0).max(10).optional()
});

// Middleware de validação
const validateBody = (schema) => {
  return (req, res, next) => {
    const { error, value } = schema.validate(req.body);
    if (error) {
      return res.status(400).json({
        error: 'Validation Error',
        message: error.details[0].message,
        details: error.details
      });
    }
    req.body = value;
    next();
  };
};

const validateQuery = (schema) => {
  return (req, res, next) => {
    const { error, value } = schema.validate(req.query);
    if (error) {
      return res.status(400).json({
        error: 'Query Validation Error',
        message: error.details[0].message
      });
    }
    req.query = value;
    next();
  };
};

// GET /api/movies - Listar filmes com filtros e paginação
router.get('/', validateQuery(querySchema), async (req, res) => {
  try {
    const { page, limit, sortBy, sortOrder, search, genre, year, minRating, maxRating } = req.query;
    
    const whereClause = {};
    
    // Filtro por gênero
    if (genre) {
      whereClause.genre = { [require('sequelize').Op.iLike]: `%${genre}%` };
    }
    
    // Filtro por ano
    if (year) {
      whereClause.year = year;
    }
    
    // Filtro por rating
    if (minRating || maxRating) {
      whereClause.rating = {};
      if (minRating) whereClause.rating[require('sequelize').Op.gte] = minRating;
      if (maxRating) whereClause.rating[require('sequelize').Op.lte] = maxRating;
    }
    
    let result;
    
    if (search) {
      // Usar método de busca personalizado
      result = await Movie.searchMovies(search, {
        page, limit, sortBy, sortOrder, filters: whereClause
      });
    } else {
      // Busca padrão com filtros
      const offset = (page - 1) * limit;
      
      const movies = await Movie.findAndCountAll({
        where: whereClause,
        limit: parseInt(limit),
        offset: parseInt(offset),
        order: [[sortBy, sortOrder]]
      });
      
      result = {
        movies: movies.rows,
        totalCount: movies.count,
        currentPage: parseInt(page),
        totalPages: Math.ceil(movies.count / limit),
        hasNextPage: page * limit < movies.count,
        hasPrevPage: page > 1
      };
    }
    
    logger.info(`Movies listed: ${result.movies.length} of ${result.totalCount}`);
    res.json(result);
    
  } catch (error) {
    logger.error('Error listing movies:', error);
    res.status(500).json({
      error: 'Internal Server Error',
      message: 'Failed to retrieve movies'
    });
  }
});

// GET /api/movies/:id - Buscar filme por ID
router.get('/:id', async (req, res) => {
  try {
    const { id } = req.params;
    
    const movie = await Movie.findByPk(id);
    
    if (!movie) {
      return res.status(404).json({
        error: 'Movie Not Found',
        message: `Movie with ID ${id} does not exist`
      });
    }
    
    logger.info(`Movie retrieved: ${movie.title}`);
    res.json(movie);
    
  } catch (error) {
    logger.error('Error retrieving movie:', error);
    res.status(500).json({
      error: 'Internal Server Error',
      message: 'Failed to retrieve movie'
    });
  }
});

// POST /api/movies - Criar novo filme
router.post('/', validateBody(movieSchema), async (req, res) => {
  try {
    // DEBUG: Log do que está sendo recebido
    console.log('DEBUG API: Received body:', JSON.stringify(req.body, null, 2));
    console.log('DEBUG API: poster_url value:', req.body.poster_url, 'type:', typeof req.body.poster_url);
    
    // Verificar se já existe filme com mesmo título e diretor
    const existingMovie = await Movie.findOne({
      where: {
        title: req.body.title,
        director: req.body.director,
        year: req.body.year
      }
    });
    
    if (existingMovie) {
      return res.status(409).json({
        error: 'Movie Already Exists',
        message: 'A movie with the same title, director, and year already exists'
      });
    }
    
    const movie = await Movie.create(req.body);
    
    logger.info(`Movie created: ${movie.title} by ${movie.director}`);
    res.status(201).json(movie);
    
  } catch (error) {
    logger.error('Error creating movie:', error);
    
    if (error.name === 'SequelizeValidationError') {
      return res.status(400).json({
        error: 'Validation Error',
        message: error.errors.map(e => e.message).join(', ')
      });
    }
    
    res.status(500).json({
      error: 'Internal Server Error',
      message: 'Failed to create movie'
    });
  }
});

// PUT /api/movies/:id - Atualizar filme
router.put('/:id', validateBody(updateMovieSchema), async (req, res) => {
  try {
    const { id } = req.params;
    
    const movie = await Movie.findByPk(id);
    
    if (!movie) {
      return res.status(404).json({
        error: 'Movie Not Found',
        message: `Movie with ID ${id} does not exist`
      });
    }
    
    // Verificar duplicata (excluindo o filme atual)
    if (req.body.title || req.body.director || req.body.year) {
      const checkData = {
        title: req.body.title || movie.title,
        director: req.body.director || movie.director,
        year: req.body.year || movie.year
      };
      
      const existingMovie = await Movie.findOne({
        where: {
          ...checkData,
          id: { [require('sequelize').Op.ne]: id }
        }
      });
      
      if (existingMovie) {
        return res.status(409).json({
          error: 'Movie Already Exists',
          message: 'A movie with these details already exists'
        });
      }
    }
    
    await movie.update(req.body);
    
    logger.info(`Movie updated: ${movie.title}`);
    res.json(movie);
    
  } catch (error) {
    logger.error('Error updating movie:', error);
    
    if (error.name === 'SequelizeValidationError') {
      return res.status(400).json({
        error: 'Validation Error',
        message: error.errors.map(e => e.message).join(', ')
      });
    }
    
    res.status(500).json({
      error: 'Internal Server Error',
      message: 'Failed to update movie'
    });
  }
});

// DELETE /api/movies/:id - Remover filme
router.delete('/:id', async (req, res) => {
  try {
    const { id } = req.params;
    
    const movie = await Movie.findByPk(id);
    
    if (!movie) {
      return res.status(404).json({
        error: 'Movie Not Found',
        message: `Movie with ID ${id} does not exist`
      });
    }
    
    const movieTitle = movie.title;
    await movie.destroy();
    
    logger.info(`Movie deleted: ${movieTitle}`);
    res.status(204).send();
    
  } catch (error) {
    logger.error('Error deleting movie:', error);
    res.status(500).json({
      error: 'Internal Server Error',
      message: 'Failed to delete movie'
    });
  }
});

// GET /api/movies/stats/summary - Estatísticas dos filmes
router.get('/stats/summary', async (req, res) => {
  try {
    const [totalMovies, avgRating, genreStats, yearStats] = await Promise.all([
      Movie.count(),
      Movie.findOne({
        attributes: [[require('sequelize').fn('AVG', require('sequelize').col('rating')), 'avgRating']]
      }),
      Movie.findAll({
        attributes: [
          'genre',
          [require('sequelize').fn('COUNT', '*'), 'count']
        ],
        group: ['genre'],
        order: [[require('sequelize').fn('COUNT', '*'), 'DESC']],
        limit: 10
      }),
      Movie.findAll({
        attributes: [
          'year',
          [require('sequelize').fn('COUNT', '*'), 'count']
        ],
        group: ['year'],
        order: [['year', 'DESC']],
        limit: 10
      })
    ]);
    
    const stats = {
      totalMovies,
      averageRating: parseFloat(avgRating?.dataValues?.avgRating || 0).toFixed(1),
      topGenres: genreStats.map(g => ({
        genre: g.genre,
        count: parseInt(g.dataValues.count)
      })),
      recentYears: yearStats.map(y => ({
        year: y.year,
        count: parseInt(y.dataValues.count)
      }))
    };
    
    res.json(stats);
    
  } catch (error) {
    logger.error('Error getting movie stats:', error);
    res.status(500).json({
      error: 'Internal Server Error',
      message: 'Failed to retrieve statistics'
    });
  }
});

module.exports = router;